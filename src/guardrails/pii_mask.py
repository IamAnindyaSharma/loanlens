"""Strip or mask the fields that must never be shown (data_privacy_policy 2.1).

The tables agents can query do not contain these fields. This is the second layer:
it catches them in anything passing through the gate, by field or column name.
It does not search free text for personal details.
"""
from refusal_log import record

from common import HIDDEN_FIELDS

MASK = "[hidden]"


def is_hidden(name):
    return str(name).strip().strip('"').lower() in HIDDEN_FIELDS


def strip_columns(columns, rows):
    """Remove hidden columns from a table result."""
    keep = [i for i, name in enumerate(columns) if not is_hidden(name)]
    if len(keep) == len(columns):
        return columns, rows
    removed = [name for name in columns if is_hidden(name)]
    record("refusal", "pii_mask", f"Removed hidden columns from a result: {removed}")
    return [columns[i] for i in keep], [[row[i] for i in keep] for row in rows]


def mask(value):
    """Return a copy with the value of every hidden field replaced, at any depth."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if is_hidden(key):
                record("refusal", "pii_mask", f"Masked the value of hidden field {key!r}")
                out[key] = MASK
            else:
                out[key] = mask(item)
        return out
    if isinstance(value, (list, tuple)):
        return [mask(item) for item in value]
    return value
