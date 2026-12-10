"""Operator-only SQLite snapshots. No credentials, SQL or team data on stdout."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .store import backend, database_path


def read_only(path):
    return sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True, timeout=8)


def check(con):
    con.execute("PRAGMA trusted_schema=OFF")
    if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or con.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("SQLite 무결성 검사에 실패했습니다.")
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"projects", "credentials"} <= tables:
        raise ValueError("조선배 데이터베이스가 아닙니다.")
    total = 0
    for pid, revision, payload in con.execute("SELECT id,revision,state FROM projects"):
        state = json.loads(payload)
        if not pid or not isinstance(revision, int) or revision < 0 or not isinstance(state, dict) or not (
                {"brief", "polls", "references", "plan"} <= state.keys()):
            raise ValueError("팀 기록 형식이 맞지 않습니다.")
        total += 1
    if not total:
        raise ValueError("프로젝트가 비어 있습니다. 원래 저장소를 확인하세요.")
    rooms = members = 0
    slack = {"slack_members", "slack_rooms", "slack_links", "slack_receipts"}
    if tables & slack:
        if not slack <= tables:
            raise ValueError("Slack 팀 정보가 완전하지 않습니다.")
        rooms = con.execute("SELECT count(*) FROM slack_rooms").fetchone()[0]
        members = con.execute("SELECT count(*) FROM slack_members").fetchone()[0]
    return {"projects": total, "channels": rooms, "members": members}


def copy_database(source, target, *, restore=False):
    """Only publish a complete, verified file. Never overwrite a running DB or older backup."""
    source, target = Path(source), Path(target)
    if target.exists() or target.is_symlink() or any(Path(str(target) + suffix).exists()
                                                     for suffix in ("-wal", "-shm", "-journal")):
        raise FileExistsError("저장 대상이 이미 있습니다. 사용하지 않은 새 파일명을 선택하세요.")
    with closing(read_only(source)) as original:
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent, prefix=".joseonbae-") as folder:
            tmp = Path(folder) / "snapshot.sqlite3"
            tmp.touch(mode=0o600, exist_ok=False)
            with closing(sqlite3.connect(tmp)) as dest:
                original.backup(dest, pages=256, sleep=0.05)
                dest.execute("PRAGMA journal_mode=DELETE")
                summary = check(dest)
                if restore:
                    # An older backup must not reactivate invitations used after it was taken.
                    with dest:
                        dest.execute("DELETE FROM credentials WHERE kind='invite'")
                        for pid, payload in dest.execute("SELECT id,state FROM projects").fetchall():
                            state = json.loads(payload)
                            if "miniapp" in state:
                                state["miniapp"]["devices"] = {}
                                state["miniapp"]["tickets"] = {}
                                dest.execute("UPDATE projects SET state=? WHERE id=?", (json.dumps(state, ensure_ascii=False), pid))
                        if dest.execute("SELECT 1 FROM sqlite_master WHERE name='slack_links'").fetchone():
                            dest.execute("DELETE FROM slack_links")
                        if dest.execute("SELECT 1 FROM sqlite_master WHERE name='slack_agenda_rooms'").fetchone():
                            from .slack_agenda import close
                            # An old snapshot cannot attest to a later delivery or revocation.
                            for pid, payload in dest.execute("SELECT id,state FROM projects").fetchall():
                                state = json.loads(payload)
                                group = state.get("facilitation")
                                if not group:
                                    continue
                                group["dm"] = {}
                                for item in group["sessions"].values():
                                    if item["status"] in ("확정","확인 중","조정 요청"):
                                        close(item,"복원 후 재확인")
                                dest.execute("UPDATE projects SET state=?, revision=revision+1 WHERE id=?",
                                             (json.dumps(state, ensure_ascii=False), pid))
                            dest.execute("UPDATE slack_agenda_rooms SET wake=NULL")
                    check(dest)
            with tmp.open("r+b") as f:
                os.fsync(f.fileno())
            os.link(tmp, target)
    return summary


def main():
    parser = argparse.ArgumentParser(description="조선배 운영 DB를 새 파일로만 백업하고 복구합니다.")
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("backup").add_argument("target", type=Path)
    commands.add_parser("verify").add_argument("source", type=Path)
    restore = commands.add_parser("restore")
    restore.add_argument("source", type=Path)
    restore.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.cmd == "backup":
        if backend() != "sqlite":
            parser.error("PostgreSQL 운영 중에는 DB 제공자의 백업 또는 pg_dump를 사용하세요.")
        result = copy_database(database_path(), args.target)
    elif args.cmd == "restore":
        result = copy_database(args.source, args.target, restore=True)
    else:
        with closing(read_only(args.source)) as con:
            result = check(con)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
