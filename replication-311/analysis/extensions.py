"""Link feasible duties to the one-year withdrawal bound and test procurement efficiency.
Run inside the analysis directory after the main and vehicle comparisons.
"""
import csv
from itertools import product
from pathlib import Path
from statistics import mean, median

root = Path(__file__).resolve().parent
dest = root/'validation/results'
dest.mkdir(parents=True,exist_ok=True)

def read(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig') as infile:
        return list(csv.DictReader(infile))

def save(name, data):
    with (dest / (name + '.csv')).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def summary(km, year, route, values):
    return dict(route_km=route, year=year, km_per_year=km, cases=len(values),
                minimum_lower_bound_kg=min(values), positive=sum(a>0 for a in values),
                above_50=sum(a>50 for a in values))

K = 77.413145
L = (10729.496448, 19312.128)
eta = median(float(t['Efficiency']) for t in read('checks/charging_measurements')) / 100
e = .270072194 * eta / 1.609344
ell = float(read('inputs/fastsim')[-1]['fresh_storage_loss_kwh_per_km'])
factors = {int(x.pop('calendar_year')): {k: float(v) for k, v in x.items()}
           for x in read('results/annual_factors')}
S = {k: float(v) for k, v in read('results/survival')[1].items()
     if k in ['width35', 'width45', 'width55', 'GB_15', 'GB_18', 'GB_21']}
assert len(S)==6
paths = ['SPS', 'SDS']
grids = ['HighRECost','LowRECost','MidCase']

def bound(y, km, curve, path, grid, extra):
    # Equations (4) and (8). Both policies have the same yearly mobility.
    # Extra is in kWh/km on the battery side. Substitution adds 50 g/km.
    s1 = S[curve]
    production = K*(factors[y]['NMC811_'+path]-s1*factors[y+1]['NMC811_'+path])
    operating = km*extra*factors[y][grid]/eta
    return production-operating-.05*9*km*(1-s1)

# First q <= 0.9. Both replacements pass the 10-year test at a 1 pp/year decline.
cells = {}
for t in sorted(read('inputs/pairs'), key=lambda t: float(t['timestamp_s'])):
    q = float(t['q'])
    if q <= .9:
        cells.setdefault(t['cell_key'], (q, float(t['r10_rel'])))
# Check the independently generated ten-year feasibility flags for both policies.
eligible = {v['cell'] for v in read('results/measured_gate')
            if v['curve']=='width45' and float(v['k'])==.01 and float(v['d'])>=1}
assert len(cells)==185 and .9*K*(1-10*.01) >= 400*e
details, summary_rows = [], []
for km in L:
    feasible = [(cell, q, r) for cell,(q,r) in cells.items()
                if .9*K*(q-.01)>=400*(e+ell*max(0, r-1))]
    assert len(feasible)==142 and {v[0] for v in feasible}==eligible
    z = []
    for (cell,q,r),curve,path,grid in product(sorted(feasible),S,paths,grids):
        amount = bound(2025,km,curve,path,grid,ell*max(0,r-1))
        z.append(amount)
        details.append(dict(cell=cell, q=q, resistance_ratio=r, km_per_year=km,
                            curve=curve, pathway=path, grid=grid, lower_bound_kg=amount))
    summary_rows.append(summary(km,2025,400,z))
assert [r['positive'] for r in summary_rows]==[5112,1704]
save('measured_400km',details)
for km,year in product(L,[2025,2035]):
    z = [bound(year,km,curve,path,grid,ell*(ratio-1))
         for curve,path,grid,ratio in product(S,paths,grids,[1.1238,1.5,2])]
    summary_rows.append(summary(km,year,201,z))
assert [r['positive'] for r in summary_rows[2:]]==[108,108,30,0]
save('bounds_summary',summary_rows)

# Equation (7). A single inspection-year order with 50% displacement.
base = bound(2025,L[0],'width45','SPS','MidCase',ell*.5)+.05*9*L[0]*(1-S['width45'])
orders = []
for eff in [.85,.86,.87,.88,.89,.90]:
    for fade,conversion,N in product([0,.05],[100,300],[1280,1600,1920,4800]):
        Q = [K*.8*.8*100*(1-fade)**i for i in range(6)]
        burden = sum(q*factors[2025+i]['MidCase']*(1/eff-1/.90) for i,q in enumerate(Q))
        credit = .5*sum(Q)*factors[2025]['LFP_SPS']/N-conversion-burden
        net = base-max(0,credit)
        orders.append(dict(efficiency=eff, fade=fade, conversion_kg=conversion,
                           N=N, waiting_saving_kg=net,
                           table_5_other_inputs=(fade==0 and conversion==100 and N==1600)))
assert sum(x['efficiency']==.90 and x['waiting_saving_kg']< -50 for x in orders)==6
save('intake_2025',orders)

# Extra common auxiliaries affect eligibility, not the differential loss in the bound.
profiles = read('field_checks/results/vehicle_profiles')
x = [float(a['share_rated_2019']) for a in profiles]
y = [float(a['share_rated_2020']) for a in profiles]
drop = mean(a-b for a,b in zip(x,y))
checks = []
for t in read('additional/efficiency_cases'):
    if t['case'] not in ('source_cells','unit_median_of_medians','current_median_of_medians'):
        continue
    for aux in [0,1,5]:
        threshold = 400*(.270072194*float(t['eta'])/1.609344+.5*ell+aux/1000)/(.90*K)
        a = {i for i,v in enumerate(x) if min(v,v-drop)>=threshold}
        b = {i for i,v in enumerate(y) if min(v,x[i])>=threshold}
        if aux==0:
            assert len(a^b)==int(t['different'])
        checks.append(dict(weighting=t['case'], common_aux_Wh_km=aux, threshold=threshold,
                           mean_rule=len(a), individual_rule=len(b), shared=len(a&b), changed=len(a^b)))
save('seasonal',checks)

assert [round(x['minimum_lower_bound_kg'],2) for x in summary_rows]==[64.72,-64.90,62.94,42.26,-68.11,-91.11]
assert [x['above_50'] for x in summary_rows]==[5112,0,108,54,0,0]
assert [t['changed'] for t in checks if t['common_aux_Wh_km']==0]==[9,4,6]
assert [t['changed'] for t in checks if t['weighting']=='source_cells']==[9,4,0]
assert len(orders)==96 and [sum(x['efficiency']==eff and x['waiting_saving_kg'] < -50 for x in orders)
                            for eff in [.85,.86,.87,.88,.89,.90]]==[0,0,0,1,3,6]
# Table 5 extends the inspection-only year across all efficiencies and displacement shares.
expanded=[]
for t in orders:
    if not t['table_5_other_inputs']:continue
    eff=t['efficiency']
    power=K*.8*.8*100
    burden=power*sum(factors[2025+i]['MidCase'] for i in range(6))*(1/eff-1/.90)
    gross=6*power*factors[2025]['LFP_SPS']/1600
    row=dict(efficiency=eff)
    for a,name in zip([0,.25,.5,1],['zero','quarter','half','full']):
        row[name]=base-max(0,a*gross-100-burden)
    assert abs(row['half']-t['waiting_saving_kg'])<1e-8
    expanded.append(row)
for src in read('results/dated_orders'):
    if (src['window']=='now' and int(src['y'])==2025 and float(src['N'])==1600
        and float(src['processing'])==100 and float(src['fade'])==0):
        row=next(u for u in expanded if u['efficiency']==float(src['eff']))
        assert all(abs(row[k]-float(src[k]))<1e-6 for k in ['zero','quarter','half','full'])
save('intake_grid',expanded)
print('Linked 142 eligible histories to 36 scenarios at each mileage. Checked six conversion efficiencies.')
