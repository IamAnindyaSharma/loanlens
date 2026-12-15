"""One SELECT over the allowed tables, naming no hidden field.

The row cap, timeout and read-only connection are enforced by run_sql itself; its
parse checks are reused here so there is one definition of what is allowed.
"""
import json

import duckdb
from pii_mask import is_hidden
from refusal_log import refuse

from common import Refusal, connect
from run_sql import MAX_ROWS, MAX_SQL_CHARS, TIMEOUT_SECONDS, _check, _walk

__all__ = ["validate", "parse", "MAX_ROWS", "TIMEOUT_SECONDS"]


def parse(con, sql):
    """The parsed form of a single SELECT, as DuckDB's JSON tree."""
    return json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])


def validate(sql, con=None):
    """Refuse the query, with a logged reason, or return its parsed form."""
    if not isinstance(sql, str) or not sql.strip():
        refuse("sql_validator", "sql must be a non-empty string", sql)
    if len(sql) > MAX_SQL_CHARS:
        refuse("sql_validator", f"Query is longer than {MAX_SQL_CHARS:,} characters", sql)
    own = con is None
    con = con or connect()
    try:
        try:
            statements = con.extract_statements(sql)
        except duckdb.Error as e:
            refuse("sql_validator", f"SQL could not be parsed: {str(e).splitlines()[0]}", sql)
        if len(statements) != 1:
            refuse("sql_validator", f"Exactly one statement is allowed, found {len(statements)}", sql)
        kind = statements[0].type.name
        if kind != "SELECT":
            refuse("sql_validator", f"Only SELECT is allowed, found {kind}. "
                                    "No statement may create, change or delete anything.", sql)
        tree = parse(con, sql)
        if not tree.get("error"):
            named = set()
            for node in _walk(tree):
                if node.get("class") == "COLUMN_REF":
                    named.update(n for n in node.get("column_names", []) if is_hidden(n))
            if named:
                refuse("sql_validator", f"These fields are never available: {sorted(named)} "
                                        "(data_privacy_policy 2.1). Remove them from the query.", sql)
        try:
            _check(con, sql)
        except Refusal as e:
            refuse("sql_validator", str(e), sql)
        return tree
    finally:
        if own:
            con.close()
