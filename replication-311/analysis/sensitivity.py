"""Alternatives to pooling positive charging test points, with one common vehicle and energy reference."""
from pathlib import Path
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parent
src=root/'inputs';res=root/'results';checks=root/'checks'
v=pd.read_csv(checks/'charging_measurements.csv',float_precision='round_trip')
par=pd.read_parquet(src/'p14_charging_conversion.parquet').set_index('quantile')
one=par.charging_efficiency_fraction
rec=pd.read_csv(checks/'charging_reconciliation.csv',float_precision='round_trip')
assert np.isclose(rec.iloc[1]['median'],one.at[.5],atol=1e-15,rtol=0)
L=pd.read_csv(src/'pairs.csv')
T=pd.read_csv(res/'field_ratios.csv').query("matched and offset==60000")
B=pd.read_csv(root/'field_checks/inputs/sessions.csv')
B['year']=B.stamp//100
B=B[B.stamp.mod(100).between(8,10)&(B.end-B.start>=40-1e-8)].groupby(['id','year']).capacity_Ah.median().unstack()/145
x,y=B[2019],B[2020]
loss=pd.read_csv(src/'fastsim.csv').iloc[-1].fresh_storage_loss_kwh_per_km
annual=pd.read_csv(res/'annual_factors.csv')
S=pd.read_csv(res/'survival.csv')
K=77.413145
medians=v.groupby('sheet_row').Efficiency.median()
assert len(medians)==36 and v.current_A.nunique()==14
cases={'source_cells':one.at[.5],'previous_join_diagnostic':rec.iloc[0]['median'],
       'unit_median_of_medians':medians.median()/100,
       'current_median_of_medians':v.groupby('current_A').Efficiency.median().median()/100,
       'source_p10':one.at[.1],'source_p90':one.at[.9]}
rows=[]
for scenario,eta in cases.items():
    e=.270072194*eta/1.609344
    d=400*e/(.9*K)
    q=400*(e+.5*loss)/(.9*K)
    a=(x>=q)&(x-(x-y).mean()>=q)
    b=(x>=q)&(y>=q)
    c=(x>=q)&(x-.015>=q)
    test=L.q*K*.9/(e+loss*(L.r10_rel-1).clip(lower=0))<400
    base=K*(annual.NMC811_SPS[0]-S.width45[1]*annual.NMC811_SPS[1])-10729.496448*loss*.5*annual.MidCase[0]/eta
    rows.append(dict(case=scenario,eta=eta,Wh_km=e*1000,q400_fresh=d,q400_r15=q,
        short_checks=test.sum(),short_cells=L.cell_key[test].nunique(),short_last_band=(T.ratio*.9<d).sum(),
        flat_15=c.sum(),common_mean=a.sum(),individual=b.sum(),both=(a&b).sum(),different=(a^b).sum(),
        conditional_base_kg=base,common_avg_kg=base*a.mean(),individual_avg_kg=base*b.mean(),
        successor_year10_k15_km=.9*K*.85/e,immediate_feasible_k15=.85>=d))
    if scenario=='source_cells':
        tbl=pd.DataFrame(dict(share_2019=x,share_2020=y,common_2020=x-(x-y).mean(),fixed_pass=c,common_pass=a,individual_pass=b))
        tbl.to_csv(root/'additional/profile_membership.csv',float_format='%.12g')
pd.DataFrame(rows).to_csv(root/'additional/efficiency_cases.csv',index=False,float_format='%.12g')
# For failed immediate comparators, keep any routes of a delayed pack visible without assigning a saving.
cells=L[L.q<=.90].drop_duplicates('cell_key')
e=.270072194*one.at[.5]/1.609344
r=[]
for k in [.01,.015,.02]:
    h=.9*K*(1-10*k)/e
    for lag in range(6):
        active=(lag==0)|(.9*K*(cells.q-lag*k)/(e+loss*(cells.r10_rel-1).clip(lower=0))>=400)
        replacement=.9*K*(1-(10-lag)*k)/e
        r.append(dict(k=k,lag=lag,immediate_year10_km=h,successor_final_km=replacement,
                      installed_if_required=int(active.sum()),jointly_feasible=int((active&(replacement>=400)).sum()),
                      valid_comparison=int((active&(replacement>=400)&(h>=400)).sum())))
pd.DataFrame(r).to_csv(root/'additional/successor_feasibility.csv',index=False,float_format='%.12g')
