# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the complete package](EV_Battery_Replication.zip) · [Instructions and data sources](analysis/) · [Rebuild comparison](analysis/checks/quick_comparison.csv) · [Plots](analysis/figures/) · [Tables](analysis/tables/) · [Equations](analysis/equations.tex)

This analysis uses 311 charging measurements, 3,142 matched checks on 228 cells and two separate vehicle panels. The policy model compares equal travel and, where relevant, equal storage output. The data do not identify how replacement changes vehicle retirement.

Five [additional tables](analysis/validation/results/) cover the conversion threshold, overlapping eligibility at 399–401 km, alternative initial retention, laboratory timing resolution and matched internal loss comparisons. The current quick run matched 71 files. The earlier source-based run remains documented separately.

Extract the ZIP in an empty directory. For the short run use Python 3.12 with the included requirements.

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

See the [complete instructions](analysis/README.md) for the full source reconstruction, limitations and input licences. [Charging audit](analysis/charger/README.md) · [Field methods](analysis/field_checks/) · [Additional checks](analysis/validation/results/)

ZIP SHA-256   `ae4ee3bc1585f03f5a66fc41f57db8552a84ad1cee9da3d9a6d27fdc184c222c`
