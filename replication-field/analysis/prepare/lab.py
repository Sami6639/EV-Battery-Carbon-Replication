"""Rebuild the two source tables following the public 6bc81f0 replication workflow."""
from pathlib import Path
import sys, yaml
import numpy as np
import pandas as pd
from src.degradation import p12_pipeline as p12
from src.vehicle_energy import p13_pipeline as p13

def rebuild(raw,inputs,log):
    root=Path(__file__).resolve().parent
    p12.PROCESSED=inputs
    p12.LUH_RAW=raw
    out=inputs
    cond=p12._condition_map()
    cap=p12.build_capacity_states(cond)
    r=p12.build_resistance_states(cond,yaml.safe_load(open(root/'src/degradation/p12_config.yaml')))
    r=r[r.soc_nom.eq(50)]
    pairs=[]
    for cell, pulses in r.groupby('cell_key'):
     c=cap[cap.cell_key.eq(cell)][['timestamp_s','reconstructed_capacity_retention','num_cycles_checkup']].rename(columns={'timestamp_s':'cap_time','reconstructed_capacity_retention':'q'})
     x=pd.merge_asof(pulses.sort_values('timestamp_s'),c.sort_values('cap_time'),left_on='timestamp_s',right_on='cap_time',direction='nearest',tolerance=86400.)
     x['lag_hours']=(x.timestamp_s-x.cap_time)/3600
     pairs.append(x.dropna(subset=['q']).sort_values('lag_hours',key=lambda s:s.abs()).drop_duplicates('cap_time'))
    p=pd.concat(pairs,ignore_index=True)
    p=p[['cell_key','condition_id','timestamp_s','q','r10_rel','r1s_rel','lag_hours']].sort_values(['cell_key','timestamp_s'])
    p['band']=pd.cut(p.q,[0,.7,.75,.8,.85,2],right=False)
    def save(df,n):df.to_csv(out/(n+'.csv'),index=False)
    save(p,'pairs')
    profile,b=p13.run_fresh_fastsim(p13.load_config());save(b,'fastsim')
    assert (len(cap),len(r),len(p),p.cell_key.nunique(),len(profile))==(3458,3164,3142,228,2136)
    assert b.cycle_trace_met.all() and not p.duplicated(['cell_key','timestamp_s']).any()
    assert (p.lag_hours.between(0,24)).all()
    cy=b.iloc[:2]
    err=cy.fresh_battery_stored_energy_draw_kwh-cy.fresh_hv_terminal_net_energy_kwh-cy.fresh_storage_loss_kwh
    assert abs(err).max()<1e-10
    # Check pair completeness with an independent within-cell closest match matrix.
    independent=[]; outside=0;duplicate=0
    for cell,pls in r.groupby('cell_key'):
        cp=cap[cap.cell_key.eq(cell)].sort_values('timestamp_s')
        A=pls.timestamp_s.to_numpy()[:,None]-cp.timestamp_s.to_numpy()[None,:]
        best={}
        for i,j in enumerate(np.abs(A).argmin(axis=1)):
            if abs(A[i,j])>86400:outside+=1;continue
            if j in best:
                duplicate+=1
                if abs(A[best[j],j])<=abs(A[i,j]):continue
            best[j]=i
        for j,i in best.items():
            independent.append([cell,pls.timestamp_s.iloc[i],cp.reconstructed_capacity_retention.iloc[j],pls.r10_rel.iloc[i],pls.r1s_rel.iloc[i],A[i,j]/3600])
    expected=pd.DataFrame(sorted(independent),columns=['cell_key','timestamp_s','q','r10_rel','r1s_rel','lag_hours'])
    pd.testing.assert_frame_equal(expected,p[expected.columns].reset_index(drop=True),check_exact=True,check_dtype=False)
    assert len(r)-len(p)==outside+duplicate
    profile.to_csv(log/'cycle_profiles.csv',index=False,float_format='%.12g')
    checks=dict(eligible_capacity=len(cap),eligible_pulses=len(r),outside_24h=outside,
                repeated_targets=duplicate,matched=len(p),cells=p.cell_key.nunique(),
                conditions=p.condition_id.nunique(),max_lag_hours=p.lag_hours.max(),
                trace_rows=len(profile),max_energy_error_kWh=abs(err).max(),
                combined_Wh_km=b.fresh_storage_loss_kwh_per_km.iloc[-1]*1000)
    print(checks,flush=True)
    pd.DataFrame([checks]).to_csv(log/'source_checks.csv',index=False,float_format='%.12g')
