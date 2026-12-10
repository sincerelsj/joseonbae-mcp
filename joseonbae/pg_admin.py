"""Create a brand new tenant store, optionally seeding it from a verified SQLite snapshot."""
import argparse
from contextlib import closing, nullcontext
import hashlib
from itertools import islice
import json
from pathlib import Path
import secrets
import sqlite3

import psycopg
from psycopg import sql

from . import postgres, recovery, slack_room, store


# Static allowlist. Never replay DDL, triggers, one-use invitations or linking codes from a backup.
TABLES = {
    "projects": ("id,revision,state", "", "id"),
    "credentials": ("hash,project,kind,actor", " WHERE kind!='invite'", "hash"),
    "slack_rooms": ("team,channel,project,creator,invite_only", "", "team,channel"),
    "slack_members": ("project,uid,actor", "", "project,uid"),
    "slack_receipts": ("hash,received", "", "hash"),
    "slack_agenda_rooms": ("team,channel,inviter,wake", "", "team,channel"),
}
PROJECT = "current_setting('joseonbae.project', true)"
HASH = "current_setting('joseonbae.credential', true)"
CHANNEL = "(team=current_setting('joseonbae.team', true) AND channel=current_setting('joseonbae.channel', true))"


def agenda_schema(pg, role):
    name = sql.Identifier(role)
    pg.execute(slack_room.AGENDA_SCHEMA)
    pg.execute("ALTER TABLE slack_agenda_rooms ENABLE ROW LEVEL SECURITY")
    pg.execute("DROP POLICY IF EXISTS scoped_agenda ON slack_agenda_rooms")
    pg.execute(sql.SQL(f"CREATE POLICY scoped_agenda ON slack_agenda_rooms TO {{}} USING ({CHANNEL}) WITH CHECK ({CHANNEL})").format(name))
    pg.execute(sql.SQL("GRANT SELECT,INSERT,UPDATE ON slack_agenda_rooms TO {}").format(name))
    # Only due routing identifiers cross the scheduler's tenant boundary.
    pg.execute("""CREATE OR REPLACE VIEW slack_due_channels WITH (security_barrier=true) AS
        SELECT team,channel FROM slack_agenda_rooms WHERE wake <= extract(epoch from now()) ORDER BY wake""")
    pg.execute("REVOKE ALL ON slack_due_channels FROM PUBLIC")
    pg.execute(sql.SQL("GRANT SELECT ON slack_due_channels TO {}").format(name))


def _schema(pg, role, store_id):
    account = pg.execute("""SELECT rolsuper,rolbypassrls,rolcreaterole,
                                   pg_has_role(oid, current_user, 'MEMBER') AS is_admin
                            FROM pg_roles WHERE rolname=%s""", (role,)).fetchone()
    if not account or any(account.values()):
        raise ValueError("권한이 제한된 별도의 실행 계정을 지정하세요.")
    if pg.execute("SELECT to_regnamespace('joseonbae') AS namespace").fetchone()["namespace"] is not None:
        raise ValueError("기존 저장소에는 덮어쓸 수 없습니다. 새 데이터베이스에서 실행하세요.")
    _install(pg, role, sql.Literal(store_id))


def _install(pg, role, identity):
    pg.execute("CREATE SCHEMA joseonbae")
    pg.execute("SET LOCAL search_path = joseonbae, pg_catalog")
    pg.execute(store.CORE_SCHEMA)
    pg.execute(slack_room.SLACK_SCHEMA)
    agenda_schema(pg, role)
    pg.execute("""CREATE TABLE slack_installations (
                app TEXT NOT NULL, team TEXT NOT NULL, installer TEXT NOT NULL, bot TEXT NOT NULL,
                sealed TEXT NOT NULL, channels TEXT NOT NULL, PRIMARY KEY(app,team))""")
    pg.execute("REVOKE ALL ON SCHEMA joseonbae FROM PUBLIC")
    pg.execute("REVOKE ALL ON ALL TABLES IN SCHEMA joseonbae FROM PUBLIC")
    name = sql.Identifier(role)
    pg.execute(sql.SQL("GRANT USAGE ON SCHEMA joseonbae TO {}").format(name))
    # Only hashes or the authenticated channel can bootstrap a project. Project data remains
    # invisible to an unscoped request. The runtime role cannot alter tables or disable RLS.
    own = "project=" + PROJECT
    workspace = "team=current_setting('joseonbae.team',true)"
    policies = {
        "slack_installations": (workspace, workspace, "SELECT, INSERT, UPDATE, DELETE"),
        "projects": ("id=" + PROJECT, "id=" + PROJECT, "SELECT, INSERT, UPDATE"),
        "credentials": (f"{own} OR hash={HASH}", own, "SELECT, INSERT, DELETE"),
        "slack_rooms": (f"{own} OR {CHANNEL}", f"{own} AND {CHANNEL}", "SELECT, INSERT"),
        "slack_members": (own, own, "SELECT, INSERT, DELETE"),
        "slack_links": (f"{own} OR (hash={HASH} AND channel=current_setting('joseonbae.channel',true))",
                        own, "SELECT, INSERT, UPDATE, DELETE"),
    }
    for table, (using, check, actions) in policies.items():
        pg.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        pg.execute(sql.SQL(f"CREATE POLICY scope ON {table} TO {{}} USING ({using}) WITH CHECK ({check})").format(name))
        pg.execute(sql.SQL(f"GRANT {actions} ON {table} TO {{}}").format(name))
    # PostgreSQL requires UPDATE privilege on at least one column to take a row lock.
    pg.execute(sql.SQL("GRANT UPDATE(hash) ON credentials TO {}").format(name))
    pg.execute(sql.SQL("GRANT SELECT,INSERT,DELETE ON slack_receipts TO {}").format(name))
    pg.execute("ALTER TABLE slack_receipts ENABLE ROW LEVEL SECURITY")
    pg.execute(sql.SQL("CREATE POLICY deduplicate ON slack_receipts TO {} USING (true) WITH CHECK (true)").format(name))
    pg.execute(sql.SQL("""CREATE VIEW storage_status AS SELECT {}::text AS store_id, {}::integer AS version,
                          {}::text AS runtime_role, EXISTS(SELECT FROM projects) AS populated""").format(
        identity, sql.Literal(postgres.VERSION), sql.Literal(role)))
    pg.execute(sql.SQL("REVOKE ALL ON storage_status FROM PUBLIC"))
    pg.execute(sql.SQL("GRANT SELECT ON storage_status TO {}").format(name))
    # All views use the caller's existing project scope. No independent copy of team data.
    source = Path(__file__).with_name("project_views.sql").read_text(encoding="utf-8")
    pg.execute(source.replace("TO jb_runtime;", "TO " + name.as_string() + ";"))


def _fingerprint(rows):
    digest = hashlib.sha256()
    count = 0
    for row in rows:
        digest.update(json.dumps(list(row), ensure_ascii=False, allow_nan=False).encode() + b"\n")
        count += 1
    return count, digest.digest()


def _transfer(source, pg, *, copy):
    existing = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table, (columns, condition, order) in TABLES.items():
        query = f"SELECT {columns} FROM {table}{condition} ORDER BY {order}"
        if copy and table in existing:
            rows = source.execute(query)
            variables = ",".join(["%s"] * len(columns.split(",")))
            with pg.cursor() as cur:
                while batch := list(islice(rows, 200)):
                    cur.executemany(f"INSERT INTO {table} ({columns}) VALUES ({variables})", batch)
        expected = _fingerprint(source.execute(query) if table in existing else [])
        sort = ",".join(col + ' COLLATE "C"' for col in order.split(","))
        with pg.cursor(name="verify_" + table) as cur:
            cur.execute(f"SELECT {columns} FROM {table} ORDER BY {sort}")
            actual = _fingerprint(row.values() for row in cur)
        if expected != actual:
            raise ValueError("복사한 팀 기록이 백업과 일치하지 않습니다.")
    if pg.execute("SELECT 1 FROM slack_links LIMIT 1").fetchone():
        raise ValueError("이전용 저장소에 연결 코드가 남아 있습니다.")


def provision(role, source_path=None, *, verify_only=False, seed_empty=False, expected_store=None):
    """Atomically create, load and compare a fresh schema. Never modify an existing one."""
    if (verify_only or seed_empty) and not source_path:
        raise ValueError("대조할 백업을 선택하세요.")
    if seed_empty and (verify_only or not expected_store):
        raise ValueError("대상 저장소 식별자를 확인하세요.")
    with closing(recovery.read_only(Path(source_path))) if source_path else nullcontext() as source:
        summary = {"projects": 0, "channels": 0, "members": 0}
        if source:
            source.execute("BEGIN")
            summary = recovery.check(source)
        with closing(postgres.connect("JOSEONBAE_PG_ADMIN_URL")) as pg, pg.transaction():
            if verify_only or seed_empty:
                if verify_only:
                    pg.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                else:
                    pg.execute("LOCK TABLE " + ", ".join("joseonbae." + name for name in
                               (*TABLES, "slack_links", "slack_installations")) + " IN ACCESS EXCLUSIVE MODE")
                    if any(pg.execute(f"SELECT 1 FROM joseonbae.{name} LIMIT 1").fetchone()
                           for name in (*TABLES, "slack_links", "slack_installations")):
                        raise ValueError("대상 저장소에 기록이 있어 이전을 중단합니다.")
                status = pg.execute("SELECT * FROM joseonbae.storage_status").fetchone()
                if status["runtime_role"] != role or status["version"] != postgres.VERSION:
                    raise ValueError("저장소 계정 또는 버전이 다릅니다.")
                store_id = status["store_id"]
                if expected_store and store_id != expected_store:
                    raise ValueError("지정한 저장소와 대상이 다릅니다.")
            else:
                store_id = secrets.token_hex(16)
                _schema(pg, role, store_id)
            if source:
                _transfer(source, pg, copy=not verify_only)
    return {**summary, "store_id": store_id}


def main():
    parser = argparse.ArgumentParser(description="새 PostgreSQL 저장소를 만들거나 이전 결과를 대조합니다.")
    parser.add_argument("action", choices=("init", "migrate", "seed-empty", "verify", "add-slack-agenda"))
    parser.add_argument("--store-id")
    parser.add_argument("--runtime-role", required=True)
    parser.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    if args.action == "add-slack-agenda":
        if not args.store_id or args.snapshot:
            parser.error("이 작업에는 --store-id가 필요합니다.")
        with closing(postgres.connect("JOSEONBAE_PG_ADMIN_URL")) as pg, pg.transaction():
            pg.execute("SET LOCAL search_path = joseonbae, pg_catalog")
            target = pg.execute("SELECT * FROM storage_status").fetchone()
            if target["store_id"] != args.store_id or target["runtime_role"] != args.runtime_role:
                parser.error("대상 저장소와 실행 계정을 확인하세요.")
            agenda_schema(pg, args.runtime_role)
        return
    if (args.action == "init") == bool(args.snapshot):
        parser.error("init 이외의 작업에는 --snapshot이 필요합니다.")
    try:
        print(json.dumps(provision(args.runtime_role, args.snapshot, verify_only=args.action == "verify",
                                   seed_empty=args.action == "seed-empty", expected_store=args.store_id)))
    except (psycopg.Error, sqlite3.Error, OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"저장소 작업 실패 ({type(exc).__name__}). 접속 권한, 새 DB, 백업을 확인하세요.\n")


if __name__ == "__main__":
    main()
