import csv
import io
from typing import Dict, List
from .load import InputError


def parse_csv(text: str) -> List[Dict[str, str]]:
    try:
        parsed = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error:
        raise InputError("not valid CSV")
    if not parsed or not parsed[0]:
        raise InputError("input is empty")
    header = parsed[0]
    if len(set(header)) != len(header):
        raise InputError("duplicate column")
    for name in ("FLD_ZONE", "SFHA_TF"):
        if name not in header:
            raise InputError("missing column " + name)
    rows = []  # type: List[Dict[str, str]]
    for cells in parsed[1:]:
        if len(cells) != len(header):
            raise InputError("row has the wrong number of fields")
        rows.append(dict(zip(header, cells)))
    return rows
