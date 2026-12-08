"""PostgreSQL runtime. Schema creation and data migration are operator-only commands."""
from contextlib import contextmanager
import os
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row

VERSION = 1
UNAVAILABLE = "팀 기록에 연결하지 못했어요. 잠시 후 다시 확인해 주세요."


def connect(variable):
    url = os.environ.get(variable, "").strip()
    if not url.startswith(("postgresql://", "postgres://")):
        raise RuntimeError("PostgreSQL 접속 설정을 확인하세요.")
    try:
        cfg = conninfo_to_dict(url)
        host = cfg.get("host", "")
        if not host or not cfg.get("dbname") or not cfg.get("user") or "service" in cfg or "hostaddr" in cfg:
            raise ValueError()
        opts = dict(autocommit=True, connect_timeout=5, row_factory=dict_row, prepare_threshold=None)
        supabase = host.endswith(".pooler.supabase.com")
        if supabase and cfg.get("port", "5432") != "5432":
            raise ValueError("Supabase Session pooler를 사용하세요.")
        if host not in {"127.0.0.1", "::1"}:
            root = str(Path(__file__).with_name("supabase-root.crt")) if supabase else "system"
            opts.update(sslmode="verify-full", sslrootcert=cfg.get("sslrootcert", root), gssencmode="disable")
        raw = psycopg.connect(url, **opts)
        try:
            # Set session options after connecting. Supavisor can reject startup 'options'.
            raw.execute("SET search_path = pg_catalog, joseonbae")
            raw.execute("SET statement_timeout = 15000")
            raw.execute("SET lock_timeout = 5000")
            return raw
        except Exception:
            raw.close()
            raise
    except (psycopg.Error, ValueError, TypeError):
        # Neither endpoint, password, query text nor failed row should reach Slack or the LLM.
        raise RuntimeError(UNAVAILABLE) from None


class Connection:
    """An autocommit connection with explicit transactions around each project operation."""
    def __init__(self, raw):
        self.raw = raw

    def close(self):
        self.raw.close()

    @contextmanager
    def transaction(self):
        try:
            with self.raw.transaction():
                yield
        except psycopg.errors.UniqueViolation:
            raise ValueError("다른 변경이 먼저 저장됐어요. 팀 현황에서 다시 확인해 주세요.") from None
        except psycopg.Error:
            raise RuntimeError(UNAVAILABLE) from None

    def execute(self, query, params=()):
        # Only static application queries use the SQLite qmark convention. Values stay bound.
        return self.raw.execute(query.replace("?", "%s"), params)

    def bind(self, **scope):
        if not scope or not scope.keys() <= {"project", "credential", "team", "channel"}:
            raise ValueError("팀 접근 범위를 확인하세요.")
        expressions = ", ".join("set_config(%s, %s, true)" for _ in scope)
        values = [item for key, val in scope.items() for item in ("joseonbae." + key, val)]
        self.raw.execute("SELECT " + expressions, values)


def connect_runtime():
    expected = os.environ.get("JOSEONBAE_STORE_ID", "").strip()
    if not expected:
        raise RuntimeError("운영 저장소 식별자가 필요합니다.")
    raw = connect("JOSEONBAE_PG_URL")
    try:
        row = raw.execute("""SELECT s.*, current_user AS login, r.rolsuper, r.rolbypassrls,
                                    row_security_active('joseonbae.projects') AS protected
                             FROM joseonbae.storage_status s JOIN pg_roles r ON r.rolname=current_user""").fetchone()
        if not row or row["store_id"] != expected or row["version"] != VERSION or row["login"] != row["runtime_role"]:
            raise RuntimeError("연결한 DB의 식별자, 버전 또는 실행 계정이 다릅니다.")
        if row["rolsuper"] or row["rolbypassrls"] or not row["protected"]:
            raise RuntimeError("팀별 접근 제한을 적용하는 전용 DB 계정이 필요합니다.")
        if os.getenv("JOSEONBAE_REQUIRE_EXISTING_DB") == "1" and not row["populated"]:
            raise RuntimeError("기존 프로젝트를 찾지 못했습니다. 저장소 연결과 복구본을 확인하세요.")
        return Connection(raw)
    except Exception as exc:
        raw.close()
        if isinstance(exc, RuntimeError):
            raise
        raise RuntimeError(UNAVAILABLE) from None
