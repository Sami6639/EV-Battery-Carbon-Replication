"""Optional audit of the original project. Argument: MANUSCRIPT_WORK_PACKAGE/data/processed/ directory."""
from pathlib import Path
import sys,numpy as np,pandas as pd
from charger.prepare_charging import matrix
root=Path(__file__).resolve().parent
if not __debug__:raise SystemExit('Assertions required')
folder=Path(sys.argv[1])
def read(n):return pd.read_parquet(folder/(n+'.parquet'))
report=[]
def ok(test,n,detail):
    report.append([test,n,detail]);print(test,n,detail)
keys=['vehicle_test_id','current_a']
frames=[]
for q,k in [('Efficiency','charging_efficiency_percent'),('Powerfactor','power_factor'),('Reactive_power','reactive_power_var')]:
    frames.append(matrix(q).drop(columns='sheet_row').rename(columns={'vehicle_label':keys[0],'current_A':keys[1],q:k}))
x=frames[0].merge(frames[1],how='outer').merge(frames[2],how='outer')
archive=read('sevdari_charging_efficiency_observations')
def ordered(t):return t[x.columns].sort_values(list(x.columns)).reset_index(drop=True)
pd.testing.assert_frame_equal(ordered(x),ordered(archive),check_exact=True,check_dtype=False)
ok('archived_three_table_join',len(x),'All keys and all three measured quantities match including missing entries.')
v=x.charging_efficiency_percent
q=(v[v.between(0,100,inclusive='right')]/100).quantile([.1,.5,.9])
assert np.array_equal(q.values,read('p14_charging_conversion').sort_values('quantile').charging_efficiency_fraction.to_numpy())
ok('archived_quantiles',len(q),'Exact match for archived P10, median and P90.')
for z in ['battery_manufacturing_pathways','vehicle_survival','grid_pathways']:
    a=read('p14_'+z)
    pd.testing.assert_frame_equal(a,pd.read_parquet(root/'inputs'/('p14_'+z+'.parquet')),check_exact=True)
    ok('unchanged_'+z,len(a),'Full archived input matches.')
for file,col,target in [('nhts_vehicle_use_observations','annual_km',[3218.688,10729.496448,19312.128]),('nhts_long_distance_observations','long_distance_km',[201.1744])]:
    x=read(file);t=x.loc[(x[col]>=0)&x.survey_weight.gt(0)].sort_values(col,kind='stable')
    w=t.survey_weight
    y=np.interp([.25,.5,.75] if len(target)==3 else [.5],(w.cumsum()-w/2)/w.sum(),t[col])
    if len(target)==1:assert round(y[0],4)==target[0]  # distance is stored to four decimal places
    else:np.testing.assert_allclose(y,target,rtol=0,atol=1e-6)
    ok(file,len(t),str(y))
A=pd.read_csv(root/'results/annual_factors.csv')
S=pd.read_csv(root/'results/survival.csv')
for width in (3.5,4.5,5.5):
    raw=1/(1+np.exp((np.arange(8,19)-16.1*1.0067**5)/width))
    np.testing.assert_allclose(raw/raw[0],S['width'+str(round(10*width))],atol=1e-10,rtol=0)
ok('US_survival',33,'Age-eight conditional logistic survival, 3 scales and 11 dates.')
m=read('llamas_pack_manufacturing_ghg')
for c in ['LFP','NMC811']:
    for path in ['SPS','SDS']:
        w=m[(m.chemistry==c)&m.pathway.isin(['Current',path])].sort_values('calendar_year')
        np.testing.assert_allclose(np.interp(A.calendar_year,w.calendar_year,w.pack_ghg_kgco2e_per_kwh),A[c+'_'+path],atol=1e-8,rtol=0)
ok('manufacturing',104,'Two chemistries, two pathways, 26 dates.')
ci=read('cambium_2024_average_grid_ci')
g=read('p14_grid_pathways')
reg=g[g.geography_level=='GEA_REGION']
for (c,r),w in ci.groupby(['scenario','region']):
    v=w.sort_values('calendar_year')
    actual=reg[(reg.scenario==c)&(reg.region==r)].sort_values('calendar_year')
    np.testing.assert_allclose(np.interp(actual.calendar_year,v.calendar_year,v.grid_ci_gco2e_per_kwh),actual.grid_ci_gco2e_per_kwh,rtol=0,atol=1e-8)
assert len(reg)==1404
ok('regional_grid',len(reg),'Annual regional interpolation. National demand weights retained from the archive.')
h=read('tum_id3_vehicle_energy_validation_summary')
assert np.allclose(h.tum_wltp_net_battery_wh_per_km,133.52505,rtol=0,atol=1e-6)
ok('ID3_reference',len(h),'Archived terminal Wh/km matches to six significant figures.')
pd.DataFrame(report,columns=['check','rows_or_points','outcome']).to_csv(sys.argv[2],index=False)
