"""No result describing fewer than 10 loans (data_privacy_policy 4.1).

A result does not say how many loans are behind each row, so the query is
rewritten to count them: hidden count columns are added, rows with fewer than 10
loans are dropped, and the counts are removed again.

That is only reliable for simple queries, so only these are accepted: a summary
over ONE table, with WHERE, GROUP BY, HAVING, ORDER BY and LIMIT. Inside a
summary function, every FILTER condition, and every branch of a CASE or other
condition, must cover 0 loans or at least 10.

What this does not stop: subtracting one allowed total from another; a median or
quantile equalling one borrower's value; conditions disguised as arithmetic.
"""
import copy
import json

from refusal_log import record, refuse
from sql_validator import parse

MIN_GROUP = 10
PREFIX = "_guard_"

AGGREGATES = {"count", "count_star", "sum", "avg", "mean", "median", "quantile", "quantile_cont",
              "quantile_disc", "stddev", "stddev_samp", "stddev_pop"}
QUANTILES = {"quantile", "quantile_cont", "quantile_disc"}
QUANTILE_RANGE = (0.1, 0.9)   # beyond this a quantile is in effect the minimum or maximum
SCALARS = {"+", "-", "*", "/", "//", "%", "||", "~~", "!~~", "~~*", "!~~*", "round", "floor",
           "ceil", "ceiling", "abs", "sqrt", "ln", "log", "log10", "power", "pow", "year", "month",
           "quarter", "date_part", "date_trunc", "strftime", "lower", "upper", "trim", "length",
           "substr", "substring", "concat", "starts_with", "contains", "prefix", "suffix"}
# These pick between values, so inside a summary they act as hidden conditions
NOT_INSIDE_AGGREGATE = {"greatest", "least", "nullif"}
BOOLEAN_FUNCTIONS = {"~~", "!~~", "~~*", "!~~*", "starts_with", "contains", "prefix", "suffix"}
CLASSES = {"COLUMN_REF", "CONSTANT", "FUNCTION", "COMPARISON", "CONJUNCTION", "OPERATOR",
           "BETWEEN", "CASE", "CAST", "TYPE"}
OPERATORS = {"OPERATOR_NOT", "OPERATOR_IS_NULL", "OPERATOR_IS_NOT_NULL", "COMPARE_IN",
             "COMPARE_NOT_IN", "OPERATOR_COALESCE"}

SUPPORTED = ("To rewrite: ask for a summary over one table, for example "
             "SELECT grade, count(*), avg(default_flag) FROM loans WHERE issue_year = 2015 "
             "GROUP BY grade.")
WIDEN = ("To rewrite: make the group larger by removing a filter or grouping by fewer or broader "
         "columns (for example grade instead of sub_grade, or all years instead of one).")


def _no(reason, hint, sql):
    refuse("small_group_suppression", f"{reason} {hint}", sql)


def _expressions(value):
    """Direct child expressions of a node, at any nesting of lists and plain dicts."""
    if isinstance(value, dict):
        if "class" in value:
            yield value
        else:
            for item in value.values():
                yield from _expressions(item)
    elif isinstance(value, list):
        for item in value:
            yield from _expressions(item)


def _children(node):
    for key, value in node.items():
        yield from _expressions(value)


def _every(node):
    yield node
    for child in _children(node):
        yield from _every(child)


def _arguments(function):
    """The argument expressions of a function call."""
    return [a["expression"] for a in function.get("arguments", [])]


def _is_aggregate(node):
    return node.get("class") == "FUNCTION" and node.get("function_name", "").lower() in AGGREGATES


def _is_condition(node):
    cls = node.get("class")
    if cls in ("COMPARISON", "CONJUNCTION", "BETWEEN"):
        return True
    if cls == "OPERATOR":
        return node.get("type") != "OPERATOR_COALESCE"
    return cls == "FUNCTION" and node.get("function_name") in BOOLEAN_FUNCTIONS


def _is_null(node):
    if not node:
        return True
    return node.get("class") == "CONSTANT" and node.get("literal", {}).get("kind") == "NULL_LITERAL"


def _templates(con):
    """Small parsed pieces used to build the counting expressions."""
    node = parse(con, "SELECT count(*) FILTER (WHERE (NOT COALESCE(a, false)) AND b) FROM loans")
    count = node["statements"][0]["node"]["select_list"][0]
    conjunction = count["filter"]
    negation = conjunction["children"][0]
    coalesce = negation["children"][0]
    return count, conjunction, negation, coalesce


class _Builder:
    def __init__(self, con):
        self.count, self.conjunction, self.negation, self.coalesce = _templates(con)

    def true_or_false(self, condition):
        node = copy.deepcopy(self.coalesce)
        node["children"][0] = copy.deepcopy(condition)
        return node

    def negate(self, condition):
        node = copy.deepcopy(self.negation)
        node["children"] = [self.true_or_false(condition)]
        return node

    def counter(self, conditions, alias):
        """count(*), restricted to the loans meeting all the conditions."""
        node = copy.deepcopy(self.count)
        node["alias"] = alias
        if not conditions:
            node["filter"] = None
        elif len(conditions) == 1:
            node["filter"] = self.true_or_false(conditions[0])
        else:
            joined = copy.deepcopy(self.conjunction)
            joined["children"] = [self.true_or_false(c) for c in conditions]
            node["filter"] = joined
        return node


def _check_expression(node, sql, inside=False):
    cls = node.get("class")
    if cls == "WINDOW":
        _no("Window functions (OVER) are not allowed.", SUPPORTED, sql)
    if cls == "SUBQUERY":
        _no("Subqueries are not allowed.", SUPPORTED, sql)
    if cls == "STAR":
        _no("SELECT * would list individual loans.", SUPPORTED, sql)
    if cls not in CLASSES or (cls == "OPERATOR" and node.get("type") not in OPERATORS):
        _no(f"This kind of expression is not supported ({node.get('type', cls)}).", SUPPORTED, sql)
    if cls == "FUNCTION":
        name = node.get("function_name", "").lower()
        if name in AGGREGATES:
            if inside:
                _no("A summary function inside another is not supported.", SUPPORTED, sql)
            if name in QUANTILES:
                _check_quantile(node, sql)
            inside = True
        elif name in NOT_INSIDE_AGGREGATE:
            if inside:
                _no(f"{name} is not allowed inside a summary function.",
                    "To rewrite: apply it to the summary instead, or use a FILTER condition.", sql)
        elif name not in SCALARS:
            _no(f"Function not allowed: {name}. min, max, list and similar functions return one "
                "borrower's value.",
                f"To rewrite: use {', '.join(sorted(AGGREGATES - {'count_star'}))}; "
                "for the spread of a value use quantile_cont between 0.1 and 0.9.", sql)
    for child in _children(node):
        _check_expression(child, sql, inside)


def _check_quantile(node, sql):
    arguments = _arguments(node)
    low, high = QUANTILE_RANGE
    try:
        fraction = float(arguments[1]["literal"]["text"])
        good = low <= fraction <= high
    except (IndexError, KeyError, TypeError, ValueError):
        good = False
    if not good:
        _no("A quantile near 0 or 1 is one borrower's value.",
            f"To rewrite: use a single fraction from {low} to {high}, "
            "for example quantile_cont(int_rate, 0.9).", sql)


def _check_columns(aggregate, columns, sql):
    """Inside a summary only real columns, and loan_id only to be counted."""
    counted = None
    arguments = _arguments(aggregate)
    if aggregate["function_name"].lower() == "count" and len(arguments) == 1:
        counted = arguments[0]
    for node in _every(aggregate):
        if node.get("class") != "COLUMN_REF":
            continue
        name = node["column_names"][-1].lower()
        if name not in columns:
            _no(f"{name!r} inside a summary function is not a column of the table.",
                "To rewrite: use the column itself, not a name defined elsewhere in the query.", sql)
        if name == "loan_id" and node is not counted:
            _no("loan_id may only be counted, because it picks out single loans.",
                "To rewrite: filter on a group such as grade, purpose or issue_year.", sql)


def _conditions(node, context, found, build):
    """Collect every set of loans a summary function can single out."""
    if node.get("class") == "CASE":
        earlier = []
        for check in node.get("case_checks", []):
            when, then = check["when_expr"], check["then_expr"]
            branch = context + [build.negate(e) for e in earlier] + [when]
            if not _is_null(then):
                found.append(branch)
            _conditions(then, branch, found, build)
            earlier.append(when)
        otherwise = node.get("else_expr")
        rest = context + [build.negate(e) for e in earlier]
        if otherwise and not _is_null(otherwise):
            found.append(rest)
            _conditions(otherwise, rest, found, build)
        return
    if _is_condition(node):
        found.append(context + [node])
        found.append(context + [build.negate(node)])
        return
    for child in _children(node):
        _conditions(child, context, found, build)


def _aggregates_in(node):
    if _is_aggregate(node):
        yield node
        return
    for child in _children(node):
        yield from _aggregates_in(child)


def rewrite(con, sql, tree):
    """Return (sql_to_execute, number_of_count_columns_added), or refuse."""
    node = tree["statements"][0]["node"]
    if node.get("type") != "SELECT_NODE":
        _no("UNION, INTERSECT and EXCEPT are not allowed.", SUPPORTED, sql)
    if node.get("cte_map", {}).get("map"):
        _no("WITH clauses are not allowed.", SUPPORTED, sql)
    table = node.get("from_table") or {}
    if table.get("type") == "JOIN":
        _no("Joins are not allowed.", SUPPORTED, sql)
    if table.get("type") != "BASE_TABLE":
        _no("The query must read from exactly one table.", SUPPORTED, sql)
    if node.get("sample") or table.get("sample"):
        _no("Sampling is not allowed.", SUPPORTED, sql)
    if node.get("qualify"):
        _no("QUALIFY is not allowed.", SUPPORTED, sql)
    modifiers = node.get("modifiers", [])
    for modifier in modifiers:
        if modifier.get("type") == "DISTINCT_MODIFIER":
            _no("SELECT DISTINCT can show a value held by fewer than 10 loans.",
                "To rewrite: use GROUP BY with a count, for example "
                "SELECT purpose, count(*) FROM loans GROUP BY purpose.", sql)
        if modifier.get("type") not in ("ORDER_MODIFIER", "LIMIT_MODIFIER", "LIMIT_PERCENT_MODIFIER"):
            _no(f"Not supported: {modifier.get('type')}.", SUPPORTED, sql)
    if len(node.get("group_sets", [])) > 1:
        _no("ROLLUP, CUBE and GROUPING SETS are not allowed.",
            "To rewrite: run one GROUP BY query for each level you need.", sql)

    selected = node.get("select_list", [])
    order = [o["expression"] for m in modifiers if m.get("type") == "ORDER_MODIFIER"
             for o in m.get("orders", [])]
    where = [node["where_clause"]] if node.get("where_clause") else []
    having = [node["having"]] if node.get("having") else []
    grouped = node.get("group_expressions", [])
    for expression in selected + order + where + having + grouped:
        if expression.get("type") == "STAR" and expression in order:
            continue  # ORDER BY ALL
        _check_expression(expression, sql)
    if any(_is_aggregate(n) for e in where + grouped for n in _every(e)):
        _no("Summary functions belong in SELECT or HAVING.", SUPPORTED, sql)

    summaries = [a for e in selected for a in _aggregates_in(e)]
    grouping = bool(grouped) or node.get("aggregate_handling") == "FORCE_AGGREGATES"
    if not grouping and not summaries:
        _no("This would list individual loans.", SUPPORTED, sql)
    if any(str(e.get("alias", "")).lower().startswith(PREFIX) for e in selected):
        _no(f"Column names starting with {PREFIX} are reserved.", "To rewrite: choose another name.",
            sql)

    columns = {r[0].lower() for r in con.execute(f'DESCRIBE "{table["table_name"]}"').fetchall()}
    build = _Builder(con)
    singled_out = []
    for aggregate in [a for e in selected + order + having for a in _aggregates_in(e)]:
        _check_columns(aggregate, columns, sql)
        context = []
        if aggregate.get("filter"):
            context = [aggregate["filter"]]
            singled_out.append(context)
        for argument in _arguments(aggregate):
            _conditions(argument, context, singled_out, build)

    unique = []
    seen = set()
    for conditions in singled_out:
        key = json.dumps(_without_positions(conditions), sort_keys=True)
        if key not in seen:
            seen.add(key)
            unique.append(conditions)

    changed = copy.deepcopy(tree)
    added = [build.counter([], f"{PREFIX}n")]
    added += [build.counter(c, f"{PREFIX}c{i}") for i, c in enumerate(unique)]
    changed["statements"][0]["node"]["select_list"] += added
    executed = con.execute("SELECT json_deserialize_sql(?::JSON)", [json.dumps(changed)]).fetchone()[0]
    return executed, len(added)


def _without_positions(value):
    if isinstance(value, dict):
        return {k: _without_positions(v) for k, v in value.items() if not k.startswith("query_location")}
    if isinstance(value, list):
        return [_without_positions(v) for v in value]
    return value


def apply(sql, result, added):
    """Drop small groups from a run_sql result and remove the count columns.

    Returns (columns, rows, dropped_row_count), or refuses.
    """
    columns = result["columns"][:-added]
    kept, dropped = [], 0
    for row in result["rows"]:
        values, counts = row[:-added], row[-added:]
        loans, parts = counts[0], counts[1:]
        if loans < MIN_GROUP:
            dropped += 1
            continue
        if any(0 < part < MIN_GROUP for part in parts):
            _no(f"A condition inside a summary function picks out fewer than {MIN_GROUP} loans "
                "within a group.",
                "To rewrite: remove the condition, make it broader, or group by fewer columns so "
                "that each side of the condition covers at least 10 loans (or none).", sql)
        kept.append(values)
    if dropped and not kept:
        _no(f"Every group in this result has fewer than {MIN_GROUP} loans, so none can be reported.",
            WIDEN, sql)
    if dropped:
        record("suppressed", "small_group_suppression",
               f"Dropped {dropped} group(s) with fewer than {MIN_GROUP} loans", subject=sql)
    return columns, kept, dropped
