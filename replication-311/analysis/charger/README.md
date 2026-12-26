# Charger data and reconciliation

Source: Kristian Sevdari (2024), *Experimental validation of onboard electric vehicle chargers to improve the efficiency of smart charging operation – dataset*, [DTU Data, version 1](https://doi.org/10.11583/DTU.25425262.v1). Associated [research article by Sevdari and colleagues (2023)](https://doi.org/10.1016/j.seta.2023.103512). The three original XLSX workbooks and Readme.txt are redistributed unchanged under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Computations and audit tables are derived here. The uploader's original request to cite the paper is in Readme.txt. Source filenames and SHA-256 values appear in source.json.

## Unit of analysis

Efficiency_3phase_data.xlsx, worksheet Ark1, uses 36 test rows and 14 current levels from 6 to 32 A in 2 A steps. Of the 504 matrix positions, 189 are missing and 4 are zero. Each positive value up to 100% is retained once by workbook row and current level. The separate curtailed single-phase tests are excluded. The 311 positive points do not represent independent vehicles. The pooled median gives a greater contribution to units tested at more currents. It estimates a reference input for the model. It does not estimate a fleet average.

## Why the archive recorded 353

The original source script src/preprocessing/p11_pipeline.py (lines 95–99 in the source archive) reshaped the three matrices and combined them by vehicle label and current. The two 2017 VW e-Golf tests share a label. For each of seven currents, two efficiency rows matched two power-factor rows and two reactive-power rows, even where a secondary value was missing. This multiplied each of the 14 positive efficiency values by four. In total 297 other readings and 56 joined rows survived the positive-value filter in src/lifecycle_inputs/p14_pipeline.py. Source rows 31 and 32 have different measured values and both remain in the corrected sample. The corrected approach does not join other workbooks to estimate efficiency.

The checks directory contains each positive measurement with its previous weight, the 56-row join trace and both sets of quantiles. A second published analysis also distinguishes the two test units and counts [311 points](https://www.mdpi.com/2032-6653/17/9/490). The old 353-row result is invalid as a count of measurements. It is used solely to diagnose the processing error.

## Verification and sensitivity

Every rebuild starts by checking all three workbook hashes. The script first reconstructs the former join for the audit, then calculates quantiles from the source efficiency sheet alone. A separate sorted-median check uses the saved 311 rows. The central estimate enters the road load and operating conversion through one shared input file. The 10th and 90th percentiles are empirical stress cases. The unit and current medians in additional/efficiency_cases.csv give equal weight to each unit median or each current-level median, respectively. They leave wall consumption fixed. These are alternative weighting rules, not confidence bounds. Field eligibility is evaluated at the last mileage band, with hypothetical 90% initial retention. The seasonal profiles use the rated capacity and a resistance ratio of 1.5.

An optional historical comparison requires the original project archive. Run the following command from the analysis root with its processed directory as the first argument.

    python audit_archive.py /path/to/MANUSCRIPT_WORK_PACKAGE/data/processed audit.csv

The saved output is checks/upstream.csv. The audit compares all 854 merged rows, including missing values, and the three legacy quantiles. It checks the NHTS weighted distances, the annual production interpolation and regional grid series, the ID.3 reference and the US survival curve. The upstream private archive is unnecessary for all primary calculations. National load-weighted grid inputs are compared to the archived table without constructing new regional demand weights.
