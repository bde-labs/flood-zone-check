# flood-zone-check

Find inconsistent FEMA flood hazard fields (zone, SFHA flag, BFE, depth, subtype) in a CSV export, offline.

[![Checks](https://github.com/bde-labs/flood-zone-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/flood-zone-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing
uvx --from git+https://github.com/bde-labs/flood-zone-check flood-zone-check ZONES.csv

# Or install as a CLI command
pipx install git+https://github.com/bde-labs/flood-zone-check
flood-zone-check ZONES.csv

# Or clone the repository and run the module on the bundled synthetic samples
git clone https://github.com/bde-labs/flood-zone-check.git && cd flood-zone-check
python3 -B -m flood_zone_check samples/clean.csv
bash check
```

Output of `python3 -B -m flood_zone_check samples/clean.csv` (exit code 0):

```text
summary: 0 findings, 0 info in 9 rows
```

Part of the output of `python3 -B -m flood_zone_check samples/bad.csv` (exit code 1):

```text
row 1: FLD_ZONE: zone-domain: zone "ae" is not in the FEMA zone list
row 2: SFHA_TF: sfha-flag: zone AE needs SFHA_TF T but it is F
row 5: V_DATUM: conditional-fields: V_DATUM is set but STATIC_BFE has no usable number
row 13: STATIC_BFE: sentinel: info: -9999 is a FEMA Null placeholder, not a measurement
row 16: ZONE_SUBTY: subtype-zone: subtype FLOODWAY is not used on zone X
...
summary: 21 findings, 1 info in 18 rows
```

## Usage

This offline tool checks CSV field consistency only. It is not a flood zone determination; only an official determination counts. The samples are synthetic data only.

Run from this directory:

```
python3 -B -m flood_zone_check samples/clean.csv
```

Use `-` to read standard input. Exit 0 means no findings (info lines may be present), 1 means findings, and 2 means an input or command error.

[Table 14 of the FEMA FIRM Database Technical Reference, November 2024](https://www.fema.gov/sites/default/files/documents/fema_rm-firm-database-technical-reference-nov-2024.pdf) is the closed zone list and subtype table used here. The FEMA Domain Tables Technical Reference, with full zone and subtype lists, was not read. How NFHL web-service exports name and fill these fields was not checked. Coastal subtype restrictions require location information and are not checked. Field consistency rules include DVT 2.8.2.10 and 2.8.2.11 from the [National Flood Hazard Layer guidance, November 2023](https://www.fema.gov/sites/default/files/documents/National_Flood_Hazard_Layer_Guidance_Nov_2023.pdf).

In FEMA's tables, -9999 means Null and -8888 means not populated. This tool shows them as info lines, not measurements.

## Contributing

Bug reports and rule ideas are welcome in [issues](https://github.com/bde-labs/flood-zone-check/issues). Questions and usage notes go in [discussions](https://github.com/bde-labs/flood-zone-check/discussions). Run `bash check` before you open a pull request; it runs the unit tests and the bundled samples.
