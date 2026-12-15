"""Tool: column names and types of the tables the SQL agent may query."""
from common import ALLOWED_TABLES, HIDDEN_FIELDS, Refusal, call, connect


def list_schema(table=None):
    def work(_):
        if table is not None and table not in ALLOWED_TABLES:
            raise Refusal(f"Unknown or restricted table: {table!r}. "
                          f"Available: {', '.join(ALLOWED_TABLES)}")
        con = connect()
        try:
            result = {}
            for name in ([table] if table else ALLOWED_TABLES):
                result[name] = [{"column": r[0], "type": r[1]}
                                for r in con.execute(f"DESCRIBE {name}").fetchall()
                                if r[0].lower() not in HIDDEN_FIELDS]
        finally:
            con.close()
        return {"tables": result}, result

    return call("schema", {"table": table}, work)
