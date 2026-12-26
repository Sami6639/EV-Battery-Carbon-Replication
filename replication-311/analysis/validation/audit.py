"""Check policy, field, storage and factorial results in a rebuilt directory."""
import csv, math, statistics as st
from collections import Counter
from pathlib import Path
root_path=Path(__file__).resolve().parents[1]
out=root_path/'validation/results'
out.mkdir(parents=True,exist_ok=True)
def require(ok,message):
    if not ok:
        raise ValueError(message)
def check(x,y,tol=1e-6):
    require(math.isclose(x,y,rel_tol=0,abs_tol=tol),f'Different values {x} vs {y}')
def read(path):
    with (root_path/(path+'.csv')).open(encoding='utf-8-sig') as fp: return list(csv.DictReader(fp))
def write(name,cols,rows):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as a:
        tab=csv.writer(a,lineterminator='\n')
        tab.writerow(cols)
        tab.writerows(rows)
def f(x,key):
    return float(x[key])
# Use the unrounded, pooled efficiency and the published energy conversion.
charger=read('checks/charging_measurements')
require(len(charger)==len({(r['sheet_row'],r['current_A']) for r in charger})==311,'Charger key mismatch')
eta=st.median(f(x,'Efficiency') for x in charger)/100
K=77.413145
e=.270072194*eta/1.609344
ell=f(read('inputs/fastsim')[-1],'fresh_storage_loss_kwh_per_km')
L=10729.496448
S=[f(v,'width45') for v in read('results/survival')]
factors=read('results/annual_factors')
require(factors[0]['calendar_year']=='2025','Check origin')
M=[K*f(t,'NMC811_SPS') for t in factors]
grid=[f(t,'MidCase') for t in factors]
cells=[r for r in read('results/measured_gate') if r['curve']=='width45' and f(r,'k')==.01]
require(len(cells)==len({r['cell'] for r in cells})==185,'Unexpected number of landmark cells')
def pass_now(q,r):
    return K*.90*q >= 400*(e+ell*max(0,r-1))
def delay(q,r):
    # The successor always covers 400 km over ten years at a loss of one percentage point per year.
    return max([0]+[d for d in range(1,6) if pass_now(q-.01*d,r) and pass_now(1-.01*(10-d),1)])
require(pass_now(.90,1),'Immediate purchase infeasible')
eligible=[r for r in cells if pass_now(f(r,'q'),f(r,'r10_rel'))]
require(len(eligible)==152,'Expected 152 currently eligible cells')
qbar=st.mean(f(x,'q') for x in eligible)
mv=[]
diff=[]
for row in cells:
    q,r=f(row,'q'),f(row,'r10_rel')
    d=delay(q,r)
    check(d,f(row,'d'))
    v=M[0]-S[d]*M[d]-L*ell*max(0,r-1)*sum(a*b for a,b in zip(S[:d],grid[:d]))/eta
    check(v,f(row,'difference'))
    diff.append(v)
    if pass_now(q,r):
        j=delay(qbar,r)
        initial=delay(q,1)
        mv.append([row['cell'],row['cond'],format(q,'.10f'),format(r,'.10f'),d,j,
                   'too_long' if j>d else ('shorter' if j<d else 'same'),initial])
require({x[5] for x in mv}=={3},'Check common-capacity decisions')
counts=Counter(x[6] for x in mv)
require(counts==Counter(too_long=40,same=42,shorter=70),'Check individual delays')
write('cell_comparison',['cell','condition','q','resistance_ratio','individual_years','mean_q_years','mean_q_vs_individual','fresh_resistance_years'],mv)
write('cell_summary',['currently_eligible','mean_q','same','too_long','shorter','all_landmarks','mean_saving_individual_all_landmarks_kg'],[[len(mv),round(qbar,10),counts['same'],counts['too_long'],counts['shorter'],len(diff),round(st.mean(diff),6)]])
# Repeat the seasonal threshold with the same five eligible 2020 profiles under two resistance assumptions.
cars=read('field_checks/results/vehicle_profiles')
require(len(cars)==20,'Check seasonal sample')
ss=[]
for r in [1,1.5]:
    ids=[x['id'] for x in cars if pass_now(f(x,'share_rated_2020'),r)]
    passes=[x for x in cars if x['id'] in ids and pass_now(f(x,'share_rated_2020')-.015,r)]
    actual=[x for x in cars if x['id'] in ids and pass_now(f(x,'share_rated_2021'),r)]
    ss.append([r,round(400*(e+(r-1)*ell)/(.9*K),10),len(ids),len(passes),len(actual)])
require([x[2:] for x in ss]==[[5,4,0],[5,3,0]],'Check thresholds')
write('seasonal_check',['resistance_ratio','required_retention','eligible_2020','projected_2021_fixed_1_5pp','observed_proxy_pass_2021'],ss)
# The end-only group contains the nine additional profiles that do not meet all four distance windows.
dist=[x for x in read('results/field_ratios') if f(x,'offset')==60000]
rows=[]
for lab,selection in [('all_four_bands','True'),('additional_endpoints','False'),('any_endpoints',None)]:
    g=[x for x in dist if selection is None or x['matched']==selection]
    rows.append([lab,len(g),sum(not pass_now(.9*f(x,'ratio'),1) for x in g)])
require([x[1:] for x in rows]==[[91,28],[9,4],[100,32]],'Check distance groups')
write('distance_check',['group','n','hypothetical_shortfall'],rows)
# Independent calculation for the inspection-only storage window. The delayed policy cannot deliver at t=0.
base=M[0]-S[1]*M[1]-L*.5*ell*grid[0]/eta
orders=[r for r in read('results/dated_orders') if f(r,'y')==2025 and r['window']=='now']
require(len(orders)==32,'Expected 32 storage configurations')
def contrast(row,alpha):
    Q=[K*.8*.8*100*(1-f(row,'fade'))**t for t in range(6)]
    prod=alpha*f(factors[0],'LFP_SPS')*sum(Q)/f(row,'N')
    operating=sum(q*g for q,g in zip(Q,grid))*(1/f(row,'eff')-1/.90)
    return base-max(0,prod-operating-f(row,'processing'))
def region(v,b):
    if v>b:return 'wait'
    if v< -b:return 'replace'
    return 'within_band'
def key(o):
    return [f(o,k) for k in ['fade','eff','processing','N']]
order_rows=[]
for row in orders:
    for k,alpha in [('zero',0),('quarter',.25),('half',.50),('three_quarters',.75),('full',1.)]:
        check(contrast(row,alpha),f(row,k))
    order_rows.append(key(row)+[round(f(row,'half'),6),round(f(row,'full'),6),region(f(row,'half'),50)])
write('order_check',['fade','efficiency','conversion_kg','lifetime_kwh_per_kwh','half_kg','full_kg','half_class_50kg'],order_rows)
require(Counter(row[-1] for row in order_rows)==Counter(wait=23,replace=6,within_band=3),'Order classification')
# Recurring-access factorial. Counts are design weights and do not represent frequencies in a fleet.
fact=[f(row,'net') for row in read('results/factorial')]
require(len(fact)==32768,'Unexpected design')
tols=[]
for t in [0,25,50,100]:
    c=Counter(region(v,t) for v in fact)
    tols.append([t,c['wait'],c['within_band'],c['replace'],len(fact)])
write('tolerance',['tolerance_kg','wait','within_band','replace','total'],tols)
require(tols[2][1:4]==[20905,7081,4782],'Check main tolerance')
# Verify yearly totals in the existing service ledger, by scenario and by policy.
service=read('results/service_ledger')
require(len(service)==384,'Service ledger')
keys=set()
for row in service:
    k=tuple(row[n] for n in ['rho','window','alpha','delay','year'])
    require(k not in keys,'Duplicated year')
    keys.add(k)
    check(f(row,'car_km')+f(row,'substitute_km'),L if f(row,'year')<2035 else 0)
    check(f(row,'recovered_kWh')+f(row,'reference_kWh'),K*.8*200)
print('Verified 185 cell decisions, 152 matched comparisons, 20 seasonal profiles, 100 distance profiles, 160 storage contrasts, 32,768 scenarios and 384 service rows.')
