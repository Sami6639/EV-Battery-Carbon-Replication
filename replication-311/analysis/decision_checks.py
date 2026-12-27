"""Conditional contrasts for the one-year delay. Run via rebuild.py after robustness.py."""
from pathlib import Path
import itertools
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
output = root / 'validation/results'

def load(path):
    return pd.read_csv(root / (path + '.csv'))

def write(name, rows):
    pd.DataFrame(rows).to_csv(output / (name + '.csv'), index=False,
                              float_format='%.12g', lineterminator='\n')

# Repeat the original many-to-many weights ONLY for the correction audit.
K = 77.413145
annual = 10729.496448
chargers = load('checks/charging_measurements')
x = load('inputs/pairs')
assert len(chargers) == 311 and not chargers.duplicated(['sheet_row','current_A']).any()
assert len(x) == 3142 and x.cell_key.nunique() == 228
old = chargers.Efficiency.repeat(chargers.previous_multiplicity.astype(int))
assert len(old) == 353 and (chargers.previous_multiplicity == 4).sum() == 14
ell = load('inputs/fastsim').fresh_storage_loss_kwh_per_km.iloc[-1]
extra = ell * (x.r10_rel - 1).clip(lower=0)
audit = []
for sample, data in [('previous_join',old), ('source_cells',chargers.Efficiency)]:
    eta = data.median()/100
    e = .270072194 * eta / 1.609344
    cap = K*.9*x.q < 400*e
    both = K*.9*x.q < 400*(e+extra)
    audit.append(dict(sample=sample, readings=len(data), median=eta, battery_Wh_km=e*1000,
                      minimum_retention=400*e/(K*.9), checks=len(x), capacity_only=cap.sum(),
                      joint=both.sum(), additional=(both & ~cap).sum(),
                      affected_cells=x.loc[both,'cell_key'].nunique()))
assert [(r['capacity_only'],r['joint']) for r in audit] == [(1102,1106),(1115,1121)]
write('charging_impact',audit)

# Equations (3) and (5). One 2025 intake, half displacement, no automotive credit.
# The service boundary stays fixed for both systems. Holding everything else
# fixed, vary ONLY the electricity required by the new reference system.
cal = load('results/annual_factors').iloc[:6]
assert list(cal.calendar_year) == list(range(2025,2031))
s1 = load('results/survival').width45.iloc[1]
travel = K*(cal.NMC811_SPS.iloc[0]-s1*cal.NMC811_SPS.iloc[1])-annual*.5*ell*cal.MidCase.iloc[0]/eta
assert abs(travel-218.167534411)<1e-6
pairs = load('validation/results/efficiency_pairs')
assert len(pairs) == 16 and not pairs.duplicated(['N','fade','conversion_kg']).any()
detail, summary = [], []
for reference in [.89,.8955,.90,.91]:
    rows = []
    for row in pairs.itertuples():
        q = K*.8*.8*100*(1-row.fade)**np.arange(6)
        gross = .5*q.sum()*cal.LFP_SPS.iloc[0]/row.N
        weight = q @ cal.MidCase.to_numpy()
        def saving(recovered):
            credit = gross-row.conversion_kg-weight*(1/recovered-1/reference)
            return travel - max(0,credit)
        a,b = saving(.88),saving(.89)
        if reference==.90:
            assert max(abs(a-row.kg_88),abs(b-row.kg_89))<1e-6
        # Also reconstruct by adjusting the pre-floor credit at the baseline.
        for rate,result in [(.88,a),(.89,b)]:
            baseline = gross-row.conversion_kg-sum(q*cal.MidCase)*(1/rate-1/.90)
            adjusted = baseline + weight*(1/reference-1/.90)
            assert abs(result-(travel-max(0,adjusted)))<1e-8
        rows.append(dict(new_efficiency=reference, fade=row.fade, conversion_kg=row.conversion_kg,
                         N=row.N,kg_88=a,kg_89=b,sign_switch=a*b<0,
                         opposite_beyond_50=(min(a,b)<-50 and max(a,b)>50)))
    detail.extend(rows)
    example, = [r for r in rows if r['fade']==0 and r['conversion_kg']==100 and r['N']==1600]
    summary.append(dict(new_efficiency=reference,pairs=len(rows),
                        sign_switches=sum(r['sign_switch'] for r in rows),
                        opposite_beyond_50=sum(r['opposite_beyond_50'] for r in rows),
                        table5_case_kg_88=example['kg_88'],table5_case_kg_89=example['kg_89']))
assert [(r['sign_switches'],r['opposite_beyond_50']) for r in summary]==[(4,0),(4,0),(2,1),(2,0)]
write('reference_pairs',detail)
write('reference_summary',summary)

# Exhaustive grouping of the two-level recurring-intake design.
# Each two-way group pools both loss levels. Three-way groups retain them.
fac = load('results/factorial')
assert len(fac)==32768 and not fac.duplicated(list(fac.columns[:15])).any()
groups = []
for (curve,km),g in fac.groupby(['curve','annual'],sort=True):
    for level,d in [('pooled',g),*list(g.groupby('pen',sort=True))]:
        n = d.net
        assert len(n)==(8192 if level=='pooled' else 4096)
        groups.append(dict(schedule=curve,annual_km=km,extra_Wh_km=level,comparisons=len(n),
                           minimum_kg=n.min(),maximum_kg=n.max(),wait_above_50=(n>50).sum(),
                           within_50=(n.abs()<=50).sum(),buy_below_minus_50=(n< -50).sum()))
g = pd.DataFrame(groups)
for h in [g[g.extra_Wh_km=='pooled'],g[g.extra_Wh_km!='pooled']]:
    assert h[['wait_above_50','within_50','buy_below_minus_50']].sum().tolist()==[20905,7081,4782]
assert g.loc[(g.schedule=='width45') & (g.annual_km<4000) & (g.extra_Wh_km=='pooled'),'wait_above_50'].item()==8192
assert g.loc[(g.schedule=='planned') & (g.annual_km>19000) & (g.extra_Wh_km!='pooled'),'buy_below_minus_50'].max()==3696
write('ranking_groups',groups)
print('Verified charging correction, four reference efficiencies and all nested decision groups.')
