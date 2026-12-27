# Beyond Battery Ageing: The Carbon Consequences of Replacement Decisions

[Download the complete package](EV_Battery_Replication.zip) · [Instructions and data sources](analysis/) · [Rebuild comparison](analysis/checks/quick_comparison.csv) · [Plots](analysis/figures/) · [Tables](analysis/tables/) · [Equations](analysis/equations.tex)

This analysis uses 311 charging measurements, 3,142 matched checks on 228 cells and two separate vehicle panels. The policy model compares equal travel and, where relevant, equal storage output. The data do not identify how replacement changes vehicle retirement.

Five [additional tables](analysis/validation/results/) cover the conversion threshold, overlapping eligibility at 399–401 km, alternative initial retention, laboratory timing resolution and matched internal loss comparisons. The [withdrawal bound](analysis/validation/withdrawal.md) adds a proof and three checks for equation (8). Before reuse at an extra 50 g CO₂e/km, the minimum saving across 108 early-exit settings is 62.94 kg under a common protective effect that cannot strengthen after installation. The analysis also reports 18 planned-service settings separately. [Joint tests](analysis/joint.py) cover seasonal selection, equations (8)–(9), higher losses, interactions and an independent reconstruction of both policies for all 32,768 pairs. The reference result depends on the energy increment. With a fixed 16.02 Wh/km increment replacing the pulse estimates, the lower bound remains positive in 22 of 36 distinct settings. These are design counts. The current quick run matched 82 files, plus five 600 dpi PNGs and five vector PDFs. The earlier source-based run remains documented separately.

Extract the ZIP in an empty directory. For the short run use Python 3.12 with the included requirements.

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

See the [complete instructions](analysis/README.md) for the full source reconstruction, limitations and input licences. [Charging audit](analysis/charger/README.md) · [Field methods](analysis/field_checks/) · [Additional checks](analysis/validation/results/)

ZIP SHA-256   `e36bdd665337e3a96657c6f6175d1dec2bc7f18e6d5bf887dd374456941c038f`
