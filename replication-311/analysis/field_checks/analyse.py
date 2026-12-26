"""Independent supplementary field checks for EST2-26-01433. See README.md before interpreting."""
from pathlib import Path
import numpy as np,pandas as pd
path=Path(__file__).resolve().parent
src=path/'inputs'
out=path/'results';out.mkdir(exist_ok=True)
def read(s):return pd.read_csv(src/(s+'.csv'))
def write(s,x):
 t=pd.DataFrame(x)
 t.to_csv(out/(s+'.csv'),index=False,float_format='%.11g')
 return t
K=77.413145;u=.9;eff=pd.read_parquet(path.parent/'inputs/p14_charging_conversion.parquet').query("scenario_id=='central_efficiency'").charging_efficiency_fraction.item();e=.270072194/1.609344*eff;length=10729.496448
ell=read('fastsim').iloc[-1].fresh_storage_loss_kwh_per_km
def threshold(distance,r=1):return distance*(e+max(r-1,0)*ell)/(K*u)
cut=threshold(400)
D=read('decomposition')
old=D.query("curve=='width45'").copy()
base=old.query("path=='SPS' and grid=='MidCase' and r==1.5").iloc[0].delta
assert len(old)==18
# Same annual calendar window for all three years. No individual charging session counts as a vehicle.
a=read('sessions')
a['year']=a.stamp//100;a['month']=a.stamp%100;a['span']=a.end-a.start
def summaries(lo=8,hi=10,span=40,var='capacity_Ah',temps=None,need=5,monthly=False):
 x=a.loc[a.month.between(lo,hi)&(a.span>=span-1e-8)&a[var].notna()].copy()
 if temps:x=x[x.temp.between(*temps)]
 count=x.groupby(['id','year']).size().unstack().reindex(columns=[2019,2020,2021]).fillna(0)
 if monthly:
  t=x.groupby(['id','year','month'])[var].median().reset_index()
  valid=t.groupby('id').size()
  x=t[t.id.isin(valid[valid==3*(hi-lo+1)].index)]
 med=x.groupby(['id','year'])[var].median().unstack().reindex(columns=count.columns).dropna()
 med=med.loc[med.index.intersection(count.loc[count.min(axis=1)>=need].index)]
 return med,count.loc[med.index]
med,num=summaries()
assert med.shape==(20,3) and num.values.sum()==4009
r=med/145
rat=med.div(med[2019],axis=0)
cols={'id':med.index}
for year in med.columns:
 cols['sessions_'+str(year)]=num[year]
 cols['Ah_'+str(year)]=med[year]
 cols['share_rated_'+str(year)]=r[year]
 cols['ratio_to_2019_'+str(year)]=rat[year]
 cols['pass_400_screen_'+str(year)]=(r[year]>=cut).astype(int)
write('vehicle_profiles',cols)
cases=[]
for label,kw in [('main',{}),('soc30',dict(span=30)),('soc50',dict(span=50)),('soc60',dict(span=60)),('restrict30to80',dict(var='fixed_Ah')),('temp30to40',dict(temps=(30,40))),('months_equal',dict(monthly=True)),('AugSep',dict(hi=9)),('SepOct',dict(lo=9)),('ten_sessions',dict(need=10)),('charge_energy_ratio',dict(var='charge_kWh'))]:
 v,f=summaries(**kw); rel=v.div(v[2019],axis=0)
 row=dict(case=label,vehicles=len(v),sessions=int(f.values.sum()),ratio_2020=rel[2020].median(),ratio_2021=rel[2021].median())
 for year in med.columns:
  row['pass_at90_'+str(year)]=(rel[year]*.90>=cut).sum()
  if label!='charge_energy_ratio':
   row['pass_rated_'+str(year)]=(v[year]/145>=cut).sum()
   row['median_Ah_'+str(year)]=v[year].median()
 cases.append(row)
write('definitions',cases)
x=read('registrations')
cohorts=[];stock=[]
for reg in ['Great Britain','United Kingdom']:
 z=x[x.region==reg].pivot(index='first_use',columns='gap',values='licensed_cars')
 for gap in [7,8,9]:
  t=z[[gap,gap+1]].dropna().astype(int)
  for idx,(a0,a1) in t.iterrows():
   cohorts.append(dict(region=reg,gap=gap,first_use=idx,year0=idx+gap,year1=idx+gap+1,n0=a0,n1=a1,ratio=a1/a0))
  for start in [2008,2011,2014]:
   y=t.loc[start:];y0,y1=y.sum()
   ratios=y.iloc[:,1]/y.iloc[:,0]
   loo=(y1-y.iloc[:,1])/(y0-y.iloc[:,0])
   stock.append(dict(region=reg,gap=gap,first=start,last=y.index.max(),cohorts=len(y),n0=y0,n1=y1,pooled=y1/y0,unweighted=ratios.mean(),min=ratios.min(),max=ratios.max(),loo_min=loo.min(),loo_max=loo.max()))
coh=write('stock_cohorts',cohorts)
s=write('stock_ratios',stock)
# No individual hazards are estimated. Substitute a net licensed-stock ratio as a transparent stress only.
gb=s[(s.region=='Great Britain')&(s.gap==8)&(s['first']==2011)].iloc[0]
assert (gb.n0,gb.n1)==(24997,24481)
prob=read('survival').iloc[1].to_dict()
del prob['years_after_conditioning']
prob.update(dict(GB_net=gb.pooled,GB_equal=gb.unweighted,GB_loo_min=gb.loo_min,GB_loo_max=gb.loo_max))
af=read('annual_factors').set_index('calendar_year')
cs=[]
for label,p in prob.items():
 for v in old.itertuples():
  m0=K*af.loc[2025,'NMC811_'+v.path]
  m1=K*af.loc[2026,'NMC811_'+v.path]
  op=length*ell*max(v.r-1,0)*af.loc[2025,v.grid]/eff
  delta=m0-p*m1-op
  if label in set(D.curve):
   h=D[(D.curve==label)&(D.path==v.path)&(D.grid==v.grid)&(D.r==v.r)]
   assert len(h)==1 and abs(h.iloc[0].delta-delta)<1e-6
  cs.append(dict(schedule=label,ratio=p,production=v.path,grid=v.grid,r=v.r,manufacture=m0-m1,avoided=(1-p)*m1,operating=op,delta=delta))
c=write('one_year_cases',cs)
fin=[]
for id0,sub in c.groupby('schedule'):
 sel=sub.query("production=='SPS' and grid=='MidCase' and r==1.5").iloc[0]
 fin.append(dict(schedule=id0,ratio=sel.ratio,min=sub.delta.min(),max=sub.delta.max(),mid=sel.delta,avoided_min=sub.avoided.min(),avoided_max=sub.avoided.max(),preserve_km_at_100g=sel.delta/.1))
write('one_year_summary',fin)
# Retrospective feasibility at matched seasonal checkpoints. No foresight or policy optimum is inferred.
rows=[]
for design,Q in [('rated',r),('relative90',rat*.9),('relative88',rat*.88),('relative92',rat*.92),('flat_decline_1pp',r.copy()),('flat_decline_1_5pp',r.copy())]:
 if design.startswith('flat'):
  for t in [1,2]:Q[2019+t]=Q[2019]-t*(.01 if design=='flat_decline_1pp' else .015)
 for dist in [201.1744,350.,400.]:
  for dr in [1.,1.5,2.]:
   for margin in ([-.02,-.01,0,.01,.02] if dist==400 and dr==1. else [0]):
    bound=threshold(dist,dr)+margin
    ok=(Q>=bound).cummin(axis=1)
    rows.append(dict(design=design,route=dist,resistance_ratio=dr,threshold_shift=margin,required_fraction=bound,pass0=ok[2019].sum(),pass1=ok[2020].sum(),pass2=ok[2021].sum()))
gate=write('route_screen',rows)
# Use internally consistent resistance in BOTH the range check and first-year carbon penalty.
# r=1 is the capacity-only limit. Observed pack resistance is unavailable here.
joint=[]
for row in gate.query("route==400 and threshold_shift==0").itertuples():
 for schedule in ('width45','GB_18','planned','GB_net'):
  p=prob[schedule]
  j=c.query('schedule==@schedule and production=="SPS" and grid=="MidCase" and r==1.5').iloc[0]
  benefit=j.manufacture+j.avoided-j.operating*(row.resistance_ratio-1)/.5
  joint.append(dict(schedule=schedule,profile=row.design,r=row.resistance_ratio,pass1=row.pass1,n=len(r),if_feasible_kg=benefit,illustrative_average_kg=benefit*row.pass1/len(r)))
write('constrained_one_year',joint)
# Independent, measured energy profiles at INL test mileages. An energy fraction, not a prediction of LEAF range.
t=read('pack_tests').set_index('miles')
pack=t/t.iloc[0]
write('pack_retention',pack.reset_index())
bounds=[]
for col in pack:
 for route in [201.1744,350.,400.]:
  fail=pack.index[pack[col]<threshold(route)]
  high=fail.min() if len(fail) else np.nan
  low=pack.index[pack.index<high].max() if len(fail) else pack.index.max()
  bounds.append(dict(pack=col,reference_km=route,threshold=threshold(route),last_pass_miles=low,first_below_miles=high))
write('pack_intervals',bounds)
assert np.array_equal(r.ge(cut).sum().to_numpy(),np.asarray([cases[0]['pass_rated_'+str(y)] for y in med.columns]))
assert np.array_equal(rat.mul(.9).ge(cut).sum().to_numpy(),np.asarray([cases[0]['pass_at90_'+str(y)] for y in med.columns]))
print('Verified all seven manuscript schedules across 18 combinations. Field analyses completed.')

# Repeated balanced subsampling, not an inferential or independent vehicle sample.
rng=np.random.default_rng(2601433)
cells=a[a.month.between(8,10)&(a.span>=40-1e-8)]
mats=[]
for (car,year,month),data in cells.groupby(['id','year','month'],sort=True):
 vals=data.capacity_Ah.values
 assert len(vals)>=3
 indices=np.argpartition(rng.uniform(size=(2000,len(vals))),2,axis=1)[:,:3]
 mats.append(vals[indices])
assert len(mats)==20*3*3
draws=np.stack(mats).reshape(20,3,3,2000,3)
balances=np.median(draws,axis=(2,4))/145
counts=(balances>=cut).cumprod(axis=1).sum(axis=0)
write('balanced_session_draws',{'draw':np.arange(1,2001),'pass2019':counts[0],'pass2020':counts[1],'pass2021':counts[2]})
# Exploratory chronological comparison: no 2021 observation enters the construction of either forecast.
# Do not infer forecasting accuracy outside this single fleet/year.
cf=[]
for shift in [-.01,0,.01]:
 h=cut+shift
 eligible=r[2020]>=h
 actual=r[2021]>=h
 for name,pred in [('unchanged',r[2020]),('loss1',r[2020]-.01),('loss1p5',r[2020]-.015),('previous_change',2*r[2020]-r[2019])]:
  ok=pred>=h
  cf.append(dict(shift=shift,model=name,n=eligible.sum(),forecast_pass=(eligible&ok).sum(),observed_proxy_pass=(eligible&actual).sum(),false_pass=(eligible&ok&~actual).sum(),false_stop=(eligible&~ok&actual).sum(),all20_mae_pp=100*(pred-r[2021]).abs().mean()))
write('chronological_check',cf)
