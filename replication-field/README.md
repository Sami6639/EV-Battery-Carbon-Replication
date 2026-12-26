# When Does Waiting to Replace an Electric Vehicle Battery Cut Emissions?

[Download the replication package](EV_Battery_Replication.zip) · [Browse the files](analysis/) · [Read the full methods and source notes](analysis/README.md)

The archive and the analysis directory contain the same 69 files. The data cover 228 laboratory cells and an independent set of charging records from 464 vehicles. Of those vehicles, 191 have usable capacity estimates and 91 meet the criteria for the complete four-band panel. The field comparison tests the sensitivity of a range margin to capacity changes. It cannot establish whether replacement extends vehicle life.

## Run the analysis

Extract the ZIP and open the extracted directory, or work inside [analysis](analysis/). With Python 3.12 in a fresh environment, run

```sh
python -m pip install -r requirements.txt
python rebuild.py --mode quick --out quick-check
```

This reproduces the 28 numerical tables and four figures from supplied inputs. [Full instructions](analysis/README.md) describe how to reconstruct the laboratory matches, FASTSim cycles and vehicle panel. The five original source archives are obtained separately. [Source metadata](analysis/prepare/sources.json) give the URLs, sizes and checksums. The [comparison record](analysis/checks/comparison.csv) reports the file-by-file checks.

## Verify the download

SHA-256 for `EV_Battery_Replication.zip`

```text
dff0ca140d0f70687813b8e205b74cc8a3276626a592a0bc71959770c0fa3a4c
```

[Checksums of the extracted files](analysis/SHA256SUMS) are included in the archive. The [earlier input release](https://github.com/Sami6639/EV-Battery-Carbon-Replication/tree/6bc81f0879cf8c12908c67111cfbd0d86716e5af/replication) remains available.
