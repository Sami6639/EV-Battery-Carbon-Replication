"""Check two purchase dates for a 400 km route and trace the energy assumptions.

The usable share of nominal energy applies to incumbent and replacement
alike. The three values are scenarios. None estimates thermal or BMS losses.
Run through rebuild.py, after the cell, energy and storage calculations.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
def read(rel):
    return pd.read_csv(ROOT / (rel+'.csv'))

def run():
    pairs = read('inputs/pairs').sort_values(['cell_key', 'timestamp_s'])
    test = read('checks/charging_measurements')
    assert len(test) == 311 and not test.duplicated(['sheet_row','current_A']).any()
    eta = test.Efficiency.median()/100
    road = .270072194 * eta / 1.609344   # kWh/km
    cycle = read('inputs/fastsim').iloc[-1]
    fresh = cycle.fresh_storage_loss_kwh_per_km
    K, route, decline = 77.413145, 400, .01
    assert len(pairs) == 3142 and pairs.cell_key.nunique() == 228
    pairs['extra'] = (pairs.r10_rel - 1).clip(lower=0) * fresh
    cohort = pairs.loc[pairs.q <= .90].drop_duplicates('cell_key')
    assert len(cohort) == 185
    screen = read('results/energy_screen')
    rows = []
    for share in (.85,.90,.95):
        # Test all ten year-ends for both policies. Resistance stays at
        # its measured ratio until replacement and starts fresh thereafter.
        e = K * share
        now = e * (1 - decline*np.arange(1,11)) / road
        later = e * (1 - decline*np.arange(1,10)) / road
        passed = e*cohort.q/(road+cohort.extra) >= route
        kept = e*(cohort.q-decline)/(road+cohort.extra) >= route
        delay = passed & kept & (later.min() >= route)
        both = delay & (now.min() >= route)
        fail = e*pairs.q/(road+pairs.extra) < route
        sub = screen.query('km==400 and window==@share and aux_Wh==0 and model=="road" and scale==1')
        assert sub.checks.item()==fail.sum() and sub.cells.item()==pairs.loc[fail,'cell_key'].nunique()
        rows.append(dict(usable_fraction=share, route_km=route, annual_loss_pp=decline*100,
                         histories=len(cohort), pass_at_inspection=passed.sum(),
                         incumbent_year_one=kept.sum(), now_year_ten_km=now[-1],
                         delayed_successor_year_ten_km=later[-1], delay_feasible=delay.sum(),
                         both_feasible=both.sum(), checks=len(pairs), shortfalls=fail.sum(),
                         affected_cells=pairs.loc[fail,'cell_key'].nunique()))
    frame = pd.DataFrame(rows)
    assert frame.pass_at_inspection.tolist() == [0,152,169]
    assert frame.both_feasible.tolist() == [0,142,166]
    # Fix fresh demand in each case. Scale only the incremental resistance loss.
    for name,base in [('road',road), ('external',.13352505+fresh),
                      ('cycle',cycle.fresh_battery_side_kwh_per_km)]:
        for factor in (1,10):
            count = (K*.90*pairs.q/(base+factor*pairs.extra) < route).sum()
            row = screen.query('km==400 and window==0.90 and aux_Wh==0 and model==@name and scale==@factor')
            assert row.checks.item() == count
    # The published percentage increases refer to a 30% capacity loss.
    # Linear scaling to 20% here is a stress assumption across technologies.
    increments = np.array([.115,.162])*road*1000*(.20/.30)
    assert np.allclose(increments, sorted(read('validation/results/loss_by_schedule').extra_Wh_km.unique()))
    assert np.isclose(read('results/factorial').pen.max(),.162*road*1000)
    storage=read('results/matched_storage')
    credit=storage.query('y==2025 and d==1 and path=="SPS" and g=="MidCase" and k==.02 and N==1600 and eff==.90 and processing==100 and alpha==.5').sort_values('reuse')
    assert credit.reuse.tolist()==[0,.25] and credit.net.round().tolist()==[198,208]
    forced=read('validation/results/forced_at_inspection')
    assert np.allclose(forced.early_min_kg,(1-forced.probability)*forced.early_min_kg.iloc[0])
    assert np.isclose(forced.loc[forced.at_threshold,'probability'].item(), 1-50/forced.early_min_kg.iloc[0])
    output=ROOT/'inference'
    output.mkdir(exist_ok=True)
    frame.to_csv(output/'usable_energy.csv',index=False,float_format='%.10g')
    print('Checked usable energy, resistance increments, conversion of energy losses, vehicle reuse and compulsory purchase.')

if __name__=='__main__':
    run()
