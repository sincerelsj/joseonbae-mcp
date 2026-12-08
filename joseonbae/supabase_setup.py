"""Render repeatably from the same DDL as pg_admin. Run the result in a NEW project's SQL editor."""
from textwrap import dedent

from psycopg import sql

from .pg_admin import _install


class Script:
    def __init__(self):
        self.lines = []

    def execute(self, statement):
        if isinstance(statement, sql.Composable):
            statement = statement.as_string()
        self.lines.append(dedent(statement).strip().rstrip(";") + ";")


def setup_sql():
    out = Script()
    out.execute("BEGIN")
    out.execute("CREATE ROLE jb_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS")
    # A constant ID per database, allocated server-side. A view must never evaluate random() on reads.
    _install(out, "jb_runtime", sql.SQL("(SELECT id FROM joseonbae.store_identity)"))
    idx = next(i for i, line in enumerate(out.lines) if line.startswith("CREATE VIEW storage_status"))
    out.lines[idx:idx] = [
        "CREATE TABLE joseonbae.store_identity AS SELECT replace(gen_random_uuid()::text, '-', '') AS id;",
        "ALTER TABLE joseonbae.store_identity ENABLE ROW LEVEL SECURITY;",
        "REVOKE ALL ON joseonbae.store_identity FROM PUBLIC;",
    ]
    out.execute("COMMIT")
    out.execute("SELECT * FROM joseonbae.storage_status")
    return "\n".join(out.lines) + "\n"


if __name__ == "__main__":
    print(setup_sql(), end="")
