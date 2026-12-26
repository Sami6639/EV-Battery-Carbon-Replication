from pathlib import Path
import numpy as np,pandas as pd
folder=Path(__file__).resolve().parent
def table(n,where='results'):return pd.read_csv(folder/where/(n+'.csv'))
assert table('session_flow','inputs').rows.sum()==16100728
cars=table('vehicle_profiles')
assert cars.id.nunique()==len(cars)==20
assert [cars['sessions_'+str(y)].sum() for y in (2019,2020,2021)]==[2720,426,863]
assert np.allclose(cars[['share_rated_2019','share_rated_2020','share_rated_2021']].median(),[.916874,.846184,.798948],atol=1e-6)
a=table('balanced_session_draws')
assert list(a.pass2020.quantile([.025,.5,.975]))==[4,5,7]
t=table('chronological_check').query('shift==0')
assert list(t.forecast_pass)==[6,4,4,0] and not t.observed_proxy_pass.any()
g=table('stock_cohorts');g=g[(g.region=='Great Britain')&(g.gap==8)&(g.first_use>=2011)]
assert g.n0.sum()==24997 and g.n1.sum()==24481
s=table('one_year_summary').set_index('schedule')
assert abs(s.loc['GB_net','ratio']-24481/24997)<1e-10
assert list(np.rint(s.loc['GB_net',['min','max','mid']]))==[159,215,160]
assert list(np.rint(s.loc['width45',['min','max','mid']]))==[217,269,218]
assert list(table('pack_intervals').query('reference_km==400').first_below_miles)==[40000,40000,30000,30000]
y=table('constrained_one_year').query('r==1.5 and schedule=="width45" and profile=="rated"').iloc[0]
assert y.pass1==5 and round(y.illustrative_average_kg)==55
r=table('route_screen').query("design=='rated' and route==400 and resistance_ratio==1 and threshold_shift==0").iloc[0]
assert (r.pass0,r.pass1,r.pass2)==(20,6,0)
print('Independent field checks passed.')
