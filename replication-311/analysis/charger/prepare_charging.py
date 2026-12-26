"""Read the DTU workbooks by row and set point. Recreate the old join for audit only."""
from pathlib import Path
import json,hashlib,zipfile,xml.etree.ElementTree as ET
import pandas as pd
import numpy as np

folder=Path(__file__).resolve().parent
def matrix(name):
    """Minimal XLSX reader for the three pinned, single-sheet matrices."""
    f=folder/(name+'_3phase_data.xlsx')
    assert hashlib.sha256(f.read_bytes()).hexdigest()==json.loads((folder/'source.json').read_text())['sha256'][f.name]
    with zipfile.ZipFile(f) as book:
        strings=[''.join(si.itertext()) for si in ET.fromstring(book.read('xl/sharedStrings.xml'))]
        sheet=ET.fromstring(book.read('xl/worksheets/sheet1.xml'))
    grid={}
    for c in sheet.findall('.//{*}c'):
        v=c.findtext('{*}v')
        if v: grid[c.get('r')]=strings[int(v)] if c.get('t')=='s' else float(v)
    cols='BCDEFGHIJKLMNO'
    assert [grid[c+'1'] for c in cols]==list(range(6,33,2))
    return pd.DataFrame([(i,grid['A'+str(i)],int(grid[c+'1']),float(grid.get(c+str(i),np.nan)))
        for i in range(2,1+sum(k.startswith('A') for k in grid)) for c in cols],
        columns=['sheet_row','vehicle_label','current_A',name])
def build(dest):
    checks=dest/'checks'
    a,b,c=[matrix(k) for k in ('Efficiency','Powerfactor','Reactive_power')]
    keys=['vehicle_label','current_A']
    assert len(a)==36*14 and not a.duplicated(['sheet_row','current_A']).any()
    assert (a.Efficiency.isna().sum(),a.Efficiency.eq(0).sum())==(189,4)
    # The archived code used label and current as implicit keys. Preserve source rows here.
    old=a.merge(b.rename(columns={'sheet_row':'pf_row'}),on=keys,how='outer').merge(
        c.rename(columns={'sheet_row':'reactive_row'}),on=keys,how='outer')
    def valid(t):return t[t.Efficiency.between(0,100,inclusive='right')].copy()
    corrected=valid(a)
    raw=valid(old)
    assert (len(old),len(raw),len(corrected))==(854,353,311)
    cnt=raw.groupby(['sheet_row','current_A']).size().rename('previous_multiplicity')
    track=corrected.join(cnt,on=['sheet_row','current_A'],validate='one_to_one')
    assert set(cnt.unique())=={1,4} and cnt.sum()==len(raw) and (cnt==4).sum()==14
    multi=track.query('previous_multiplicity>1')
    assert multi.sheet_row.unique().tolist()==[31,32] and multi.vehicle_label.unique().tolist()==['VW e-golf (2017)']
    assert multi.groupby('sheet_row').current_A.apply(list).tolist()==[list(range(6,19,2))]*2
    track.to_csv(checks/'charging_measurements.csv',index=False,float_format='%.15g')
    raw[raw.vehicle_label.eq('VW e-golf (2017)')].sort_values(['sheet_row','current_A','pf_row','reactive_row']).to_csv(
        checks/'charging_join_trace.csv',index=False,float_format='%.15g')
    stats=[]
    for code,t in [('previous_join',raw),('source_cells',corrected)]:
        v=t.Efficiency/100
        q=v.quantile([.1,.5,.9],interpolation='linear').values
        stats.append(dict(design=code,n=len(t),golf_rows=t.vehicle_label.eq('VW e-golf (2017)').sum(),p10=q[0],median=q[1],p90=q[2]))
    pd.DataFrame(stats).to_csv(checks/'charging_reconciliation.csv',index=False,float_format='%.16g')
    assert stats[0]['median']==.881989677 and stats[1]['median']==.88399285
    rows=[]
    for code,q in [('central_efficiency',.5),('higher_efficiency',.9),('lower_efficiency',.1)]:
        eta=(corrected.Efficiency/100).quantile(q,interpolation='linear')
        rows.append(dict(source_id='SRC_SEVDARI_2023',scenario_id=code,quantile=q,
            charging_efficiency_fraction=eta,l2_to_l3_multiplier=1/eta,valid_observation_count=len(corrected),
            excluded_zero_count=int(a.Efficiency.eq(0).sum()),conversion_boundary='L2_HV_BATTERY_SIDE_TO_L3_GRID_SIDE',
            atb_epa_conversion_applied=False))
    pd.DataFrame(rows).to_parquet(dest/'inputs/p14_charging_conversion.parquet',index=False)
    print('Rebuilt charging conversion from 311 positive cells. Recovered 42 surplus join rows.',flush=True)
if __name__=='__main__':build(folder.parent)
