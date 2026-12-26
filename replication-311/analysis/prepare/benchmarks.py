"""Supplementary checks, independent of the main risk and policy code."""
from pathlib import Path
import numpy as np
import pandas as pd
from itertools import product

root=Path(__file__).resolve().parents[1]
src=root/'inputs'
def rd(n):return pd.read_parquet(src/('p14_'+n+'.parquet'))
def save(n,r):pd.DataFrame(r).to_csv(src/(n+'.csv'),index=False,float_format='%.15g')
eta=rd('charging_conversion').query("scenario_id=='central_efficiency'").charging_efficiency_fraction.item()
pack=77.413145
km=10729.496448
cycle=pd.read_csv(src/'fastsim.csv').iloc[-1]
loss=cycle.fresh_storage_loss_kwh_per_km
p=pd.read_csv(src/'pairs.csv')
cap=pack*.9*p.q
extra=loss*(p.r10_rel-1).clip(lower=0)
rows=[]
for name,base in [('FASTSim',cycle.fresh_battery_side_kwh_per_km),('ID.3',.13352505+loss),('ATB',.270072194/1.609344*eta)]:
    for distance in [201.1744,400.]:
        for label,rate in [('Capacity',base),('Joint',base+extra)]:
            f=cap/rate<distance
            cells=f.groupby(p.cell_key).mean()
            rows.append(dict(reference=name,km=distance,model=label,failed_checks=f.sum(),checks=len(f),cells=len(cells),check_share=f.mean(),cell_share=cells.mean()))
save('cell_weighting',rows)
s=rd('vehicle_survival').query("survival_scenario=='central' and current_vehicle_age_years==8").set_index('years_after_conditioning').conditional_survival
grid=rd('grid_pathways').query("geography_level=='US_LOAD_WEIGHTED' and pathway_role=='PRIMARY_AVERAGE_CI'").pivot(index='calendar_year',columns='scenario',values='grid_ci_gco2e_per_kwh')/1000
mp=rd('battery_manufacturing_pathways').query("benchmark_type=='PROSPECTIVE'").set_index(['calendar_year','chemistry','pathway']).pack_ghg_kgco2e_per_kwh
def parts(y,d,g,path):
    gross=pack*(mp.loc[y,'NMC811',path]-s[d]*mp.loc[y+d,'NMC811',path])
    fac=sum(km*s[j]*grid.loc[y+j,g]/eta for j in range(d))
    return gross,fac
rows=[]
for d,g,path,r in product([1,3,5],grid.columns,['SDS','SPS'],[1.1238,1.5,2.]):
    gross,fac=parts(2025,d,g,path)
    op=loss*(r-1)*fac
    rows.append(dict(delay=d,grid=g,path=path,r10=r,avoided_production_kg=gross,extra_operation_kg=op,immediate_minus_delayed_kg=gross-op,break_even_extra_Wh_km=1000*gross/fac))
save('delay',rows)
# Historical fixed-state storage check. Kept separate from the age-dependent analysis.
keys='year delay grid path repurposing_kg stationary_eff q_delayed_removal q_old_exit q_delayed_new_exit'.split()
rows=[]
for key in product([2025,2035],[1,3,5],grid.columns,['SDS','SPS'],[100,300],[.85,.90],[.70,.78],[.65,.75],[.80,.95]):
 k=dict(zip(keys,key));y,d,g,path=key[:4]
 gross,fac=parts(y,d,g,path)
 intercept=gross-fac*loss*.5
 def term(t,q,weight):
  capacity=pack*q*.8
  slope=capacity*.5*mp.loc[y+t,'LFP',path]
  cost=k['repurposing_kg']+capacity*100*(1/k['stationary_eff']-1/.9)*grid[g].loc[y+t:y+t+5].sum()
  return [weight,slope,cost]
 terms=[term(0,.8,-1),term(d,k['q_delayed_removal'],s[d])]
 for t in range(1,11):
  w=s[t-1]-s[t] if t<10 else s[9]
  terms.extend([term(t,.80,-w),term(t,k['q_old_exit'] if t<=d else k['q_delayed_new_exit'],w)])
 w,m,c=np.array(terms).T
 def value(f):return intercept+w@np.maximum(0,m*f-c)
 knots=np.unique(np.r_[0,1,np.clip(c/m,0,1)])
 roots=[]
 for left,right in zip(knots[:-1],knots[1:]):
  l,r=value(left),value(right)
  if l*r<0:roots.append(left+(right-left)*l/(l-r))
  if l==0:roots.append(left)
 if value(1)==0:roots.append(1)
 rows.append(dict(**k,first_root=min(roots,default=np.nan),roots=len(set(roots)),delta_at_099=value(.99),delta_at_100=value(1),minimum=min(map(value,knots))))
save('storage_thresholds',rows)
