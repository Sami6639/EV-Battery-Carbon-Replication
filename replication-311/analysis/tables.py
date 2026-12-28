"""Rebuild the numeric tables. The unrounded source series remain in results/."""
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parent
o=root/'tables';o.mkdir(exist_ok=True)
def table(n):return pd.read_csv(root/'results'/(n+'.csv'))
def save(i,cols,rows):pd.DataFrame(rows,columns=cols).to_csv(o/('Table_'+str(i)+'.csv'),index=False)
def span(a,b):return f'{a:,.0f}–{b:,.0f}'
A=table('annual_factors').set_index('calendar_year')
s=table('survival')
a=[]
for y in [2025,2026,2028,2030,2035,2036,2038,2040]:
    lag=y-(2025 if y<2035 else 2035)
    p=A.loc[y]
    a.append([y,*[' / '.join('%.1f'%p[k+'_'+u] for u in ['SPS','SDS']) for k in ['NMC811','LFP']],
              ' / '.join('%.0f'%(p[j]*1000) for j in ['HighRECost','MidCase','LowRECost']),lag,
              ' / '.join('%.3f'%s.loc[lag,j] for j in ['width35','width45','width55'])])
save(1,['Year','NMC811','LFP','Grid','Lag (years)','Survival'],a)
save(2,['Route (km)','Retention','Capacity only','Joint','Cells','Consecutive','Equal cell'],
    [[round(v.km),f'{v.threshold:.1%}',v.capacity_only,v.joint,v.cells,v.consecutive,f'{v.equal_cell:.1%}'] for v in table('route_summary').itertuples()])
q=table('decomposition').query("year==2025")
a=[]
for c in ['width35','width45','width55','GB_15','GB_18','GB_21','planned']:
    z=q[q.curve==c]
    a.append([c,format(s.loc[1,c],'.1%').replace('100.0%','100%')]+[span(z[z.d==d].delta.min(),z[z.d==d].delta.max()) for d in [1,3,5]])
save(3,['Curve','First-year survival','1 year','3 years','5 years'],a)
q=table('continuous_storage')
save(4,['Year','1 year','3 years','5 years','Until exit'],[[y]+[span(g.lo.min(),g.hi.max()) for _,g in q[q.y==y].groupby('d')] for y in [2025,2035]])
z=table('dated_orders').query('y==2025 and processing==100 and N==1600 and eff==.9 and fade==0').set_index('window')
# Distinguish the main timelines from the efficiency check for 2025 intake.
cols=['zero','quarter','half','full']
rows=[[w,90]+[round(z.at[w,c]) for c in cols] for w in ['all','now','next']]
u=pd.read_csv(root/'validation/results/intake_grid.csv')
for _,v in u[u.efficiency < .9].iterrows():
    rows.append(['now',round(v.efficiency*100)]+[round(v[c]) for c in cols])
save(5,['Window','Efficiency (%)','0%','25%','50%','100%'],rows)

# Unlettered CSV names give the first panels of Tables 2 and 5.
u=pd.read_csv(root/'inference/fixed_sets.csv')
save('2B',['Inspection','Observed','Delay','Share','All cuts eligible','Minimum (kg)'],
     [[f'{v.threshold_pct:.0f}%',v.common_histories,v.eligible_n,f'{v.eligible_pct:.1f}%',v.eligible_all_three_n,f'{v.stable_min_kg:.2f}'] for v in u.itertuples()])
u=pd.read_csv(root/'inference/example_2026.csv')
w=pd.read_csv(root/'validation/results/commissioning_example.csv').sort_values('lead_years')
save('5B',['Delivery','Holding allowed','Ready at removal','One year to prepare'],
     [[2025,'No',*map(round,w.only_2025_kg)]]+[[2026,'Yes' if v.holding else 'No',round(v.ready_kg),round(v.one_year_preparation_kg)] for v in u.itertuples()])
