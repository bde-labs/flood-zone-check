# Flood zone check

This offline tool checks CSV field consistency only. It is not a flood zone determination; only an official determination counts. The samples are synthetic data only.

Run from this directory:

```
python3 -B -m flood_zone_check samples/clean.csv
```

Use `-` to read standard input. Exit 0 means no findings (info lines may be present), 1 means findings, and 2 means an input or command error.

[Table 14 of the FEMA FIRM Database Technical Reference, November 2024](https://www.fema.gov/sites/default/files/documents/fema_rm-firm-database-technical-reference-nov-2024.pdf) is the closed zone list and subtype table used here. The FEMA Domain Tables Technical Reference, with full zone and subtype lists, was not read. How NFHL web-service exports name and fill these fields was not checked. Coastal subtype restrictions require location information and are not checked. Field consistency rules include DVT 2.8.2.10 and 2.8.2.11 from the [National Flood Hazard Layer guidance, November 2023](https://www.fema.gov/sites/default/files/documents/National_Flood_Hazard_Layer_Guidance_Nov_2023.pdf).

In FEMA's tables, -9999 means Null and -8888 means not populated. This tool shows them as info lines, not measurements.
