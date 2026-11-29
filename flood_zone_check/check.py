import re
from decimal import Decimal
from typing import Dict, List, NamedTuple, Optional

ZONES = {"A", "A99", "AE", "AH", "AO", "AR", "AREA NOT INCLUDED", "D", "OPEN WATER", "V", "VE", "X"}
AV = {"A", "A99", "AE", "AH", "AO", "AR", "V", "VE"}
NUMBER = re.compile(r"\A-?[0-9]+(?:\.[0-9]+)?\Z")
ORDER = {name: i for i, name in enumerate(("zone-domain", "sfha-flag", "conditional-fields", "sentinel", "subtype-dashes", "subtype-zone", "bad-number"))}
# FEMA FIRM Database Technical Reference, November 2024, Table 14.
# These are the delivered database spellings (without punctuation dashes).
_ZONE_SUBTYPES = {
    "A": {"1 PCT ANNUAL CHANCE FLOOD HAZARD CONTAINED IN STRUCTURE", "1 PCT ANNUAL CHANCE FLOOD HAZARD CONTAINED IN CHANNEL", "AREA WITH FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM", "COASTAL FLOODPLAIN", "COMBINED RIVERINE AND COASTAL FLOODPLAIN", "RIVERINE FLOODPLAIN IN COASTAL ZONE"},
    "A99": {"AREA WITH REDUCED FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM"},
    "AE": {"1 PCT ANNUAL CHANCE FLOOD HAZARD CONTAINED IN STRUCTURE", "1 PCT ANNUAL CHANCE FLOOD HAZARD CONTAINED IN CHANNEL", "ADMINISTRATIVE FLOODWAY", "AREA OF SPECIAL CONSIDERATION", "AREA WITH FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM", "COLORADO RIVER FLOODWAY", "COMMUNITY ENCROACHMENT AREA", "DENSITY FRINGE AREA", "FLOODWAY", "FLOODWAY CONTAINED IN STRUCTURE", "FLOODWAY CONTAINED IN CHANNEL", "FLOWAGE EASEMENT AREA", "NARROW FLOODWAY", "STATE ENCROACHMENT AREA", "COASTAL FLOODPLAIN", "COMBINED RIVERINE AND COASTAL FLOODPLAIN", "RIVERINE FLOODPLAIN IN COASTAL ZONE", "RIVERINE FLOODWAY IN COMBINED RIVERINE AND COASTAL ZONE"},
    "AH": {"AREA WITH FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM"},
    "AO": {"AREA WITH FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM", "FLOODWAY"},
    "AR": {"AREA WITH REDUCED FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM"},
    "D": {"AREA WITH UNDETERMINED FLOOD HAZARD DUE TO NON ACCREDITED LEVEE SYSTEM"},
    "V": {"RIVERINE FLOODWAY SHOWN IN COASTAL ZONE", "RIVERINE FLOODWAY IN COMBINED RIVERINE AND COASTAL ZONE", "COASTAL FLOODPLAIN", "COMBINED RIVERINE AND COASTAL FLOODPLAIN", "RIVERINE FLOODPLAIN IN COASTAL ZONE"},
    "VE": {"RIVERINE FLOODWAY SHOWN IN COASTAL ZONE", "RIVERINE FLOODWAY IN COMBINED RIVERINE AND COASTAL ZONE", "COASTAL FLOODPLAIN", "COMBINED RIVERINE AND COASTAL FLOODPLAIN", "RIVERINE FLOODPLAIN IN COASTAL ZONE"},
    "X": {"0.2 PCT ANNUAL CHANCE FLOOD HAZARD", "0.2 PCT ANNUAL CHANCE FLOOD HAZARD CONTAINED IN STRUCTURE", "0.2 PCT ANNUAL CHANCE FLOOD HAZARD CONTAINED IN CHANNEL", "1 PCT DEPTH LESS THAN 1 FOOT", "1 PCT DRAINAGE AREA LESS THAN 1 SQUARE MILE", "1 PCT FUTURE CONDITIONS", "1 PCT FUTURE CONDITIONS CONTAINED IN STRUCTURE", "AREA OF MINIMAL FLOOD HAZARD", "AREA WITH REDUCED FLOOD HAZARD DUE TO ACCREDITED LEVEE SYSTEM", "AREA WITH REDUCED FLOOD HAZARD DUE TO PROVISIONALLY ACCREDITED LEVEE SYSTEM", "0.2 PCT ANNUAL CHANCE FLOOD HAZARD IN COASTAL ZONE", "0.2 PCT ANNUAL CHANCE FLOOD HAZARD IN COMBINED RIVERINE AND COASTAL ZONE"},
}
SUBTYPES = {name for names in _ZONE_SUBTYPES.values() for name in names}


class Finding(NamedTuple):
    row: int
    rule: str
    field: str
    detail: str
    info: bool


def escape(value: str) -> str:
    return value[:40].encode("unicode_escape").decode("ascii") + ("..." if len(value) > 40 else "")


def _number(value: str) -> Optional[Decimal]:
    return Decimal(value) if NUMBER.fullmatch(value) else None


def analyze(rows: List[Dict[str, str]]) -> List[Finding]:
    findings = []  # type: List[Finding]
    for index, row in enumerate(rows, 1):
        def add(rule: str, field: str, detail: str, info: bool = False) -> None:
            findings.append(Finding(index, rule, field, detail, info))
        zone = row.get("FLD_ZONE", "")
        flag = row.get("SFHA_TF", "")
        listed = zone in ZONES
        if not listed:
            add("zone-domain", "FLD_ZONE", 'zone "{}" is not in the FEMA zone list'.format(escape(zone)))
        if flag not in ("T", "F", "U", ""):
            add("sfha-flag", "SFHA_TF", 'SFHA_TF "{}" is not T, F, U or empty'.format(escape(flag)))
        elif listed:
            required = "T" if zone in AV else "F" if zone in ("X", "D") else ""
            if required and flag != required:
                add("sfha-flag", "SFHA_TF", "zone {} needs SFHA_TF {} but it is {}".format(zone, required, escape(flag) if flag else "empty"))
        values = {field: row.get(field, "") for field in ("STATIC_BFE", "DEPTH", "VELOCITY")}
        numbers = {field: _number(value) for field, value in values.items()}
        usable = {field: number is not None and number not in (Decimal(-9999), Decimal(-8888)) for field, number in numbers.items()}
        bfe, dep, vel = (usable[field] for field in ("STATIC_BFE", "DEPTH", "VELOCITY"))
        datum, length, vunit, revert = (row.get(field, "") for field in ("V_DATUM", "LEN_UNIT", "VEL_UNIT", "AR_REVERT"))
        if bfe and not datum:
            add("conditional-fields", "V_DATUM", "STATIC_BFE is set but V_DATUM is empty")
        if bfe and dep:
            add("conditional-fields", "DEPTH", "STATIC_BFE and DEPTH cannot both be set")
        if bfe and zone == "AO":
            add("conditional-fields", "STATIC_BFE", "STATIC_BFE must not be set for zone AO")
        if datum and not bfe:
            add("conditional-fields", "V_DATUM", "V_DATUM is set but STATIC_BFE has no usable number")
        if length and not (bfe or dep):
            add("conditional-fields", "LEN_UNIT", "LEN_UNIT is set but neither STATIC_BFE nor DEPTH has a usable number")
        if not length and bfe:
            add("conditional-fields", "STATIC_BFE", "STATIC_BFE is set but LEN_UNIT is empty")
        if not length and dep:
            add("conditional-fields", "DEPTH", "DEPTH is set but LEN_UNIT is empty")
        positive_velocity = vel and numbers["VELOCITY"] > 0
        if positive_velocity and not vunit:
            add("conditional-fields", "VELOCITY", "VELOCITY is set but VEL_UNIT is empty")
        if vunit and not positive_velocity:
            add("conditional-fields", "VEL_UNIT", "VEL_UNIT is set but VELOCITY is not a positive number")
        if listed and dep and zone != "AO":
            add("conditional-fields", "DEPTH", "DEPTH is set but the zone is {}, not AO".format(zone))
        if zone == "AR" and not revert:
            add("conditional-fields", "AR_REVERT", "AR_REVERT is empty but the zone is AR")
        if revert:
            if listed and zone != "AR":
                add("conditional-fields", "AR_REVERT", "AR_REVERT is set but the zone is {}, not AR".format(zone))
            if revert not in ("AE", "AO", "AH", "A", "X"):
                add("conditional-fields", "AR_REVERT", 'AR_REVERT "{}" is not one of AE, AO, AH, A, X'.format(escape(revert)))
        for field, number in numbers.items():
            if number == Decimal(-9999):
                add("sentinel", field, "info: -9999 is a FEMA Null placeholder, not a measurement", True)
            elif number == Decimal(-8888):
                add("sentinel", field, "info: -8888 is a FEMA not-populated placeholder, not a measurement", True)
        subtype = row.get("ZONE_SUBTY", "")
        if "-" in subtype:
            add("subtype-dashes", "ZONE_SUBTY", "subtype is written with dashes; FEMA delivered data uses spaces")
        if "_" in subtype:
            add("subtype-dashes", "ZONE_SUBTY", "subtype is written with underscores; FEMA delivered data uses spaces")
        name = subtype.replace("-", " ").replace("_", " ")
        if listed and name:
            if zone in ("AREA NOT INCLUDED", "OPEN WATER"):
                add("subtype-zone", "ZONE_SUBTY", "a subtype is set on zone {}, which takes none".format(zone))
            elif name not in SUBTYPES:
                add("subtype-zone", "ZONE_SUBTY", "subtype {} is not in the supported cross-walk".format(escape(name)))
            elif name not in _ZONE_SUBTYPES.get(zone, set()):
                add("subtype-zone", "ZONE_SUBTY", "subtype {} is not used on zone {}".format(escape(name), zone))
        for field, value in values.items():
            if value and numbers[field] is None:
                add("bad-number", field, "value is not a number")
    return sorted(findings, key=lambda item: (item.row, ORDER[item.rule], item.field, item.detail))
