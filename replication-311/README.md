# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the complete package](EV_Battery_Replication.zip) · [Instructions and data sources](analysis/) · [Rebuild comparison](analysis/checks/comparison.csv) · [Plots](analysis/figures/) · [Tables](analysis/tables/) · [Equations](analysis/equations.tex)

This analysis uses 311 charging measurements, 3,142 matched checks on 228 cells and two separate vehicle panels. The policy model compares equal travel and, where relevant, equal storage output. The data do not identify how replacement changes vehicle retirement.

Extract the ZIP in an empty directory. For the short run use Python 3.12 with the included requirements.

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

See the [complete instructions](analysis/README.md) for the full source reconstruction, limitations and input licences. [Charging audit](analysis/charger/README.md) · [Field methods](analysis/field_checks/) · [Additional checks](analysis/validation/results/)

ZIP SHA-256   `31cc50bc3254728270512e083ae236e8fabca6e4ee0f52349b4b1f889f14aea4`
