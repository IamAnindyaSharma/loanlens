"""Tool: run one SELECT against the allowed tables, read-only.

Limits: a single SELECT; only loans, loans_model and loans_model_24m; no table
functions; no file access; 1,000 rows (data_privacy_policy 5.1); 30 seconds.
Outcome fields such as loan_status are readable here. Hidden fields are not.
"""
import json
import threading

import duckdb

from common import ALLOWED_TABLES, Refusal, call, connect, plain

MAX_ROWS = 1000
TIMEOUT_SECONDS = 30
MAX_SQL_CHARS = 5000
BLOCKED_FUNCTIONS = {"current_setting", "getenv", "getvariable", "which_secret"}


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _check(con, sql):
    """Refuse anything that is not a single SELECT over the allowed tables."""
    try:
        statements = con.extract_statements(sql)
    except duckdb.Error as e:
        raise Refusal(f"SQL could not be parsed: {str(e).splitlines()[0]}")
    if len(statements) != 1:
        raise Refusal(f"Exactly one statement is allowed, found {len(statements)}")
    tree = json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    if tree.get("error") or len(tree.get("statements", [])) != 1:
        raise Refusal("Only a single SELECT statement is allowed")

    real_names = {r[0].lower() for r in con.execute(
        "SELECT table_name FROM duckdb_tables() UNION ALL SELECT view_name FROM duckdb_views()"
    ).fetchall()}
    nodes = list(_walk(tree["statements"][0]))
    cte_names = set()
    for node in nodes:
        cte_map = node.get("cte_map")
        if isinstance(cte_map, dict):
            cte_names.update(item["key"].lower() for item in cte_map.get("map", []))
    clash = cte_names & real_names
    if clash:
        raise Refusal(f"A WITH name may not reuse the name of a real table or view: {sorted(clash)}")

    for node in nodes:
        kind = node.get("type")
        if kind == "TABLE_FUNCTION":
            raise Refusal("Table functions are not allowed")
        if kind == "SHOW_REF":
            raise Refusal("SHOW, DESCRIBE and SUMMARIZE are not allowed; use list_schema")
        if kind == "BASE_TABLE":
            name = node.get("table_name", "").lower()
            schema = node.get("schema_name", "").lower()
            catalog = node.get("catalog_name", "").lower()
            path = [p.lower() for p in (node.get("qualified_name") or {}).get("path", [name])]
            unqualified = not schema and not catalog and len(path) == 1
            qualified_ok = (schema in ("", "main") and catalog in ("", "loanlens")
                            and all(p in ("main", "loanlens") for p in path[:-1]))
            if name in ALLOWED_TABLES and qualified_ok:
                continue
            if name in cte_names and unqualified:
                continue
            shown = ".".join(path)
            raise Refusal(f"Table not allowed: {shown}. Allowed: {', '.join(ALLOWED_TABLES)}")
        function = node.get("function_name")
        if isinstance(function, str) and function.lower() in BLOCKED_FUNCTIONS:
            raise Refusal(f"Function not allowed: {function}")


def run_sql(sql):
    def work(_):
        if not isinstance(sql, str) or not sql.strip():
            raise Refusal("sql must be a non-empty string")
        if len(sql) > MAX_SQL_CHARS:
            raise Refusal(f"Query is longer than {MAX_SQL_CHARS:,} characters")
        con = connect()
        timed_out = threading.Event()

        def stop():
            timed_out.set()
            con.interrupt()

        timer = threading.Timer(TIMEOUT_SECONDS, stop)
        try:
            _check(con, sql)
            timer.start()
            try:
                cursor = con.execute(sql)
                columns = [d[0] for d in cursor.description]
                rows = cursor.fetchmany(MAX_ROWS + 1)
            except duckdb.Error as e:
                if timed_out.is_set():
                    raise Refusal(f"Query stopped after {TIMEOUT_SECONDS} seconds")
                raise Refusal(f"Query failed: {str(e).splitlines()[0][:300]}")
        finally:
            timer.cancel()
            con.close()
        truncated = len(rows) > MAX_ROWS
        rows = plain(rows[:MAX_ROWS])
        result = {"columns": columns, "rows": rows, "row_count": len(rows), "truncated": truncated}
        order_free = sorted(rows, key=lambda r: json.dumps(r, sort_keys=True))
        return result, {"columns": columns, "rows": order_free, "truncated": truncated}

    return call("sql", {"sql": sql}, work)
