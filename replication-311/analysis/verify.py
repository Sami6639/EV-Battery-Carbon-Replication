from pathlib import Path
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parent
def r(n,dr='results'):return pd.read_csv(root/dr/(n+'.csv'))
a=r('decomposition').query("year==2025 and curve=='width45'")
b=a.merge(r('delay','inputs'),left_on=['d','r','grid','path'],right_on=['delay','r10','grid','path'],validate='one_to_one')
assert len(b)==54 and np.allclose(b.delta,b.immediate_minus_delayed_kg,rtol=0,atol=1e-7)
s=r('survival')
assert (np.diff(s.values[:,1:],axis=0)<=0).all()
p=r('pairs','inputs');f=r('first_breach');assert len(f)==3*228
assert f.groupby('km')['observed'].sum().tolist()==[0,106,166]
assert f.groupby('km').consecutive.sum().tolist()==[0,58,139]
assert r('route_summary').joint.tolist()==[0,250,1121]
assert p.cell_key.nunique()==228 and len(p)==3142
assert (r('intervention').query('h==1').net.abs()<1e-8).all()
v=r('matched_distance').query("d==1 and path=='SPS' and curve=='width45' and rho==0.5")
assert np.allclose(v.net,218.167534411-v.b*1.330279683)
assert len(r('continuous_storage'))==4608 and r('continuous_storage').lo.min()>144
assert r('storage_thresholds','inputs').roots.sum()==3
fac=r('factorial');assert len(fac)==2**15 and (fac.net<0).sum()==5848
assert len(r('factor_effects'))==15 and len(r('annual_factors'))==26
assert len(list((root/'figures').glob('*.pdf')))==5
print('All reference, trajectory, policy, storage and factorial checks passed.')
# Cross-check selection, eligibility, ages, output and policy totals from the saved tables.
g=r('measured_gate')
z=g.query("curve=='width45' and k==.01")
assert len(z)==185 and z.d.value_counts().sort_index().tolist()==[43,9,21,42,70]
assert len(g.query("not immediate_ok and k==.02"))==555
assert len(g.query("not immediate_ok and k==.015"))==555
assert g.loc[~g.immediate_ok,['d','difference']].isna().all().all()
assert np.isclose(z.difference.mean(),623.742719,atol=.001)
h=r('landmark_counts').query("D==400 and h==90").iloc[0]
assert list(h[['breach','ineligible','not_reached','pass','unresolved']])==[107,33,43,18,27]
assert r('pulse_checks').query("km==400").checks.tolist()==[1121,1124]
u=r('dated_orders').query("y==2025 and N==1600 and eff==.90 and processing==100 and fade==0")
assert np.allclose(u.half,[198.38933535,-171.939268906,577.270716744])
assert list(u.window)==['all','now','next']
v=r('service_ledger')
assert len(v)==384 and not v.duplicated(['rho','window','alpha','delay','year']).any()
assert np.allclose(v.car_km+v.substitute_km,np.where(v.year<2035,10729.496448,0))
assert np.allclose(v.recovered_kWh+v.reference_kWh,77.413145*.8*200)
assert min(v.recovered_kWh.min(),v.reference_kWh.min(),v.car_km.min(),v.substitute_km.min())>=0
for w in u.itertuples():
 a=v[(v.rho==1)&(v.window==w.window)&(v.alpha==.5)].groupby("delay").net_kg.sum()
 assert np.isclose(a[0]-a[1],w.half)
f=r('joint_frontier').query("path=='SPS' and rho==.5 and 10000<annual<11000")
assert np.rint(f.query("curve=='width45'").breakeven_premium_g).tolist()==[164,107,83]
assert np.rint(f.query("curve=='GB_18'").breakeven_premium_g).tolist()==[162,104,79]
assert np.rint(r('age_loss').query("curve=='planned' and b==0 and rho==1").net).tolist()==[28,22]
assert len(fac.query("curve=='planned' and annual>18000 and pen>22 and net<0"))==4096
print('Verified landmark, pulse, travel, recovery, capacity and dated order comparisons.')
# Independent field and service checks
raw=r('field_records','inputs')
f=r('field_flow','inputs')
assert f.vehicles.sum()==464 and f.snippets.sum()==1278277 and f.usable_vehicles.sum()==191
assert f.positive_capacity.sum()==585922 and f.both_positive.sum()==585847
assert f.segments.sum()==44022 and f.records.sum()==len(raw)==42745
a=r('field_ratios')
sets=[set(x.car) for _,x in a.groupby('offset')]
members=set.intersection(*sets)
assert len(members)==91
assert list(map(len,sets))==[163,151,100]
t=r('route_summary').loc[lambda x:x.km==400,'threshold'].item()
for car,d in raw.groupby('car'):
    gap=d.distance-d.distance.min()
    bins=[d.value[(gap>=j)&(gap<j+10000)] for j in range(0,60001,20000)]
    assert (min(map(len,bins))>=5)==(car in members)
    if car in members:
        m=a.loc[a.car==car].sort_values('offset')
        assert np.allclose(m.ratio,[np.median(v)/np.median(bins[0]) for v in bins[1:]],atol=1e-9,rtol=0)
m=a.loc[a.matched].pivot(index='car',columns='offset',values='ratio')
assert (m*.9<t).sum().tolist()==[0,2,28] and m.shape==(91,3)
assert (m[60000]*.88<t).sum()==67 and (m[60000]*.92<t).sum()==6
b=r('service_thresholds')
assert np.allclose(b.required_months*10729.496448/12*b.premium_g_km/1000,b.net_before_substitution)
assert np.allclose(b.query("curve=='width45' and path=='SPS' and premium_g_km==100").required_months,[2.4400156,1.2286320])
print('Verified field eligibility, all complete profiles and additional service thresholds.')
# Independent recalculation from each actual observation, with a conventional sorted median.
points=r('charging_measurements','checks')
assert len(points)==311 and not points.duplicated(['sheet_row','current_A']).any()
assert points.sheet_row.nunique()==36 and points.current_A.nunique()==14
assert (points.Efficiency.gt(0)&points.Efficiency.le(100)).all()
eta=sorted(points.Efficiency)[155]/100
assert abs(eta-.88399285)<1e-14
old=np.repeat(points.Efficiency.to_numpy(),points.previous_multiplicity)
assert len(old)==353 and abs(np.median(old)/100-.881989677)<1e-14
assert (points.previous_multiplicity==4).sum()==14
assert len(r('charging_join_trace','checks'))==56
cal=pd.read_parquet(root/'inputs/p14_charging_conversion.parquet')
assert (cal.valid_observation_count==311).all() and (cal.excluded_zero_count==4).all()
assert np.allclose(cal.sort_values('quantile').charging_efficiency_fraction,np.percentile(points.Efficiency,[10,50,90])/100,atol=1e-14,rtol=0)
assert np.allclose(cal.l2_to_l3_multiplier*cal.charging_efficiency_fraction,1,atol=1e-14,rtol=0)
e=eta*.270072194/1.609344
K=77.413145*.9
ell=r('fastsim','inputs').iloc[-1].fresh_storage_loss_kwh_per_km
crit=400*e/K
assert abs(t-crit)<1e-11
for v in r('route_summary').itertuples():
    fail=p.q*K < v.km*(e+ell*np.maximum(0,p.r10_rel-1))
    assert (int(fail.sum()),p.loc[fail,'cell_key'].nunique())==(v.joint,v.cells)
    assert (p.q*K<e*v.km).sum()==v.capacity_only
    assert (fail&fail.groupby(p.cell_key).shift(1,fill_value=False)).groupby(p.cell_key).any().sum()==v.consecutive
p=p.sort_values(['cell_key','timestamp_s']).copy()
p['required']=400*(e+ell*np.maximum(0,p.r10_rel-1))/K
p['age']=(p.timestamp_s-p.groupby('cell_key').timestamp_s.transform('min'))/86400
bounds=[];cases=[];gate=[]
for name,z in p.groupby('cell_key'):
    days=z.age.values
    ok=(z.q>=z.required).values
    stop=int(ok.sum())
    assert ok[:stop].all() and not ok[stop:].any()
    bounds.append([min(180,days[stop-1]),min(180,days[stop]) if stop<len(z) else 180])
    ix=np.flatnonzero(z.q.values<=.9)
    if not len(ix):cases.append('not_reached');continue
    i=ix[0]
    cases.append('ineligible' if not ok[i] else 'breach' if stop<len(z) and days[stop]<=days[i]+90 else 'pass' if days[stop-1]>=days[i]+90 else 'unresolved')
    gate.append((name,max(0,min(5,int(np.floor((z.q.iloc[i]-z.required.iloc[i])/.01))))))
assert pd.Series(cases).value_counts().to_dict()=={k:int(h[k]) for k in ['breach','ineligible','not_reached','pass','unresolved']}
assert np.allclose(np.mean(bounds,axis=0),r('wait_bounds').query("km==400 and horizon==180")[['mean_min_days','mean_max_days']].values,rtol=0,atol=1e-8)
assert dict(gate)==g.query("curve=='width45' and k==.01").set_index('cell').d.to_dict()
assert K*(1-.015*10)/e < 400 < K*(1-.015*9)/e
a=r('successor_feasibility','additional')
assert a.query("k==.015").valid_comparison.sum()==0 and a.query("k==.015 and lag==1").jointly_feasible.item()==138
s=r('profile_membership','additional')
assert (s.fixed_pass.sum(),s.common_pass.sum(),s.individual_pass.sum(),(s.common_pass&s.individual_pass).sum())==(20,4,5,0)
assert np.array_equal(s.individual_pass,s.share_2020>=400*(e+.5*ell)/K)
assert np.array_equal(s.common_pass,(s.share_2019-(s.share_2019-s.share_2020).mean())>=400*(e+.5*ell)/K)
assert r('rq1_capacity','additional').query('shift_pp==0').passes.tolist()==[20,4,0,5]
assert r('rq3_timing','additional').iloc[0][['opposite','wait_to_buy','buy_to_wait']].tolist()==[3264,1892,0]
assert (fac.net.abs()<=50).sum()==7081
assert all(len(r('Table_'+str(i),'tables'))==n for i,n in enumerate([8,3,7,2,8],1))
print('Verified workbook counts, quantiles, cell intervals, successor feasibility, additional comparisons and tables.')
