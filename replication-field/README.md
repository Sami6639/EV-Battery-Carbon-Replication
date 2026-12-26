# When Does Waiting to Replace an Electric Vehicle Battery Cut Emissions?

[Download the ZIP](EV_Battery_Replication.zip) · [Browse all 94 files](analysis/) · [Read the methods](analysis/README.md) · [LaTeX equations](analysis/equations.tex)

## What determines whether the purchase can wait?

The laboratory checks cover 228 cells. A separate panel follows 91 of 464 vehicles over four distance bands. Further tests use seasonal charging records from 20 commercial vehicles, four road-tested packs and six Great Britain licensing cohorts. These sources use different units and remain separate.

At fresh resistance the seasonal charge proxy meets the reference 400 km requirement for 20, six and zero profiles in successive years. At an assumed resistance ratio of 1.5, five profiles remain eligible after one year. A one-year saving of 218 kg CO₂e per eligible profile therefore averages 55 kg over all 20, assigning zero delay to the others. This comparison uses next year's measurements retrospectively. It does not estimate actual journeys or a causal effect on retirement.

## Run and verify

Extract the ZIP and work inside the extracted directory or use [analysis](analysis/). Run with Python 3.12 in a fresh environment.

```sh
sha256sum -c SHA256SUMS
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

This route checks 40 result tables and draws five figures. The [full rebuild](analysis/README.md) additionally obtains inputs from [five core archives](analysis/prepare/sources.json) and [21 further files](analysis/field_checks/sources.json), matches the laboratory checks and runs FASTSim. The [comparison log](analysis/checks/comparison.csv) covers seven input tables, 40 results and two diagnostics. The pack test table is transcribed. See [source credits and limits](analysis/field_checks/README.md) for the derived data and fixed inputs.

ZIP SHA-256 is `06b62aedc0278219d804fb9881940f1b66c2ee3b4382d02b4c735b36457b8320`.
