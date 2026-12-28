from pathlib import Path
import os
os.environ.setdefault("SOURCE_DATE_EPOCH","1798243200")
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter
P=Path(__file__).resolve().parent
O=P/'figures';O.mkdir(exist_ok=True)
def read(n):return pd.read_csv(P/'results'/(n+'.csv'))
navy='#153549';teal='#087C78';amber='#AA4814';muted='#586D79';grey='#D3DFE0'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'text.color':navy,'axes.labelcolor':navy,'axes.edgecolor':muted,'xtick.color':navy,'ytick.color':navy,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False,'axes.titlelocation':'left','axes.titleweight':'bold','axes.titlesize':10,'pdf.fonttype':42,'svg.fonttype':'none'})
def save(f,i):
    for ext in ['png','pdf']:f.savefig(O/('Figure_'+str(i)+'.'+ext),dpi=600,bbox_inches='tight',pad_inches=.06)
    plt.close(f)
f,ax=plt.subplots(figsize=(7.45,2.9));ax.axis('off');ax.set_xlim(-3.2,17.35);ax.set_ylim(-1,4.7)
for t,label in [(0,'Decision'),(3,'Purchase if active'),(8,'Vehicle exit'),(10,'Contract end'),(14,''),(16,'')]:
    ax.plot([t,t],[.18,3.66],ls=':',color=grey)
    ax.text(t,-.09,str(t),ha='center',va='top')
for t,lab,h in [(0,'Inspection',4.16),(3,'Later purchase',3.7),(8,'Exit',4.16),(10,'Travel ends',3.7),(14,'Last delivery ends',4.16),(16,'Contract ends',3.7)]:ax.text(t,h,lab,ha='center',fontsize=8.7)
for i,name in enumerate(['Replace now','Wait 3 years','Keep to exit']):
    y=3-i*1.22;j=[0,3,8][i];ax.text(-.28,y,name,ha='right',va='center',fontsize=8.7,weight='bold')
    for lo,hi,c in [(0,j,teal),(j,8,navy),(8,10,'#B1BFC5')]:
        if lo<hi:ax.plot([lo,hi],[y,y],lw=8,c=c,solid_capstyle='butt')
    if j<8:
        ax.plot(j,y,'o',mec='white',ms=7,color=navy)
        ax.plot([j,j+6],[y-.29]*2,lw=2.7,color=amber,solid_capstyle='butt')
    ax.plot([8,14],[y-.49]*2,lw=2.7,color=amber,solid_capstyle='butt')
ax.text(-.4,-.09,'Years elapsed',ha='right',va='top',fontsize=9.0)
ax.axvspan(14,16,ymin=.207,ymax=.765,color='#e4edf0',zorder=-1)
ax.text(15,1.75,'Reference storage',rotation=90,ha='center',va='center',fontsize=8.45)
for xx,co,lab in [(-3.1,teal,'Installed pack'),(1.35,navy,'New pack'),(5.1,'#B1BFC5','Substitute travel'),(10.45,amber,'Eligible storage')]:
    ax.plot([xx,xx+.7],[-.74]*2,c=co,lw=4);ax.text(xx+.9,-.74,lab,va='center',fontsize=8.5)
save(f,1)
a=read('wait_bounds')
f=plt.figure(figsize=(7.15,5.2))
gs=f.add_gridspec(2,3,height_ratios=[1,1.16],wspace=.18,hspace=.87)
axes=[f.add_subplot(gs[0,j]) for j in range(3)]
f.text(.012,.996,'A   Time before the first shortfall in laboratory testing',weight='bold',size=10)
f.text(.012,.465,'B   Capacity labels relative to each vehicle’s first mileage band',weight='bold',size=10)
for i,(ax,T) in enumerate(zip(axes,[90,180,365])):
    ax.set_title(str(T)+' laboratory days',fontsize=9.5,pad=8)
    ax.grid(axis='x',color=grey,lw=.55);ax.set_axisbelow(True)
    for j,r in enumerate(a[a.horizon==T].itertuples()):
        c=[navy,teal,amber][j];h=2-j
        ax.plot([r.frac_min,r.frac_max],[h,h],color=c,lw=3,marker='o',ms=4)
        ax.text((r.frac_min+r.frac_max)/2,h+.21,f'{r.frac_min:.0%}–{r.frac_max:.0%}',ha='center',fontsize=9.3,color=c,weight='bold')
    ax.set(yticks=[0,1,2],yticklabels=['400 km','350 km','201 km'],ylim=(-.36,2.63),xlim=(.26,1.17),xticks=[.4,.6,.8,1])
    if i:ax.tick_params(labelleft=False)
    ax.xaxis.set_major_formatter(PercentFormatter(1,0));ax.tick_params(length=0,pad=5,labelsize=9.3)
f.text(.515,.534,'Mean share of each laboratory horizon',ha='center',fontsize=9.3)
b=f.add_subplot(gs[1,:])
a=read('field_ratios').query('matched')
cut=read('route_summary').query('km==400').threshold.item()/.9
b.axvline(1,color=muted,lw=.9,ls=':')
b.axvline(cut,color=amber,lw=1.1,ls='--')
b.text(cut,.99,'400 km margin',va='bottom',ha='center',transform=b.get_xaxis_transform(),color=amber,fontsize=9.3)
b.text(1,.99,'Baseline',va='bottom',ha='center',transform=b.get_xaxis_transform(),color=muted,fontsize=9.3)
for j,(off,w) in enumerate(a.groupby('offset')):
    h=2-j
    vals=np.sort(w.ratio.to_numpy())
    # Each point is one vehicle. Alternating offsets separate close observations.
    rng=np.random.default_rng(12+j)
    b.scatter(vals,h+rng.uniform(-.18,.18,len(vals)),s=7,alpha=.58,lw=0,c=np.where(vals<cut,amber,teal))
    v=np.median(vals)
    b.scatter([v],[h],s=38,c=navy,marker='D',lw=.6,edgecolors='white',zorder=4)
    b.text(1.076,h,format(v,'.1%'),fontsize=9.3,va='center',weight='bold',ha='left')
b.set(xlim=(.907,1.1),ylim=(-.43,2.5),yticks=[0,1,2],yticklabels=['60–70','40–50','20–30'],xticks=[.92,.96,1,1.04,1.08])
b.tick_params(length=0,pad=5,labelsize=9.3)
b.xaxis.set_major_formatter(PercentFormatter(1,0))
b.set_ylabel('Recorded distance\n(1,000 units)',fontsize=9.3)
b.set_xlabel('Later median as a share of the initial median',fontsize=9.3)
save(f,2)
f=plt.figure(figsize=(7.64,5.24))
gs=f.add_gridspec(2,2,height_ratios=[1,1.03],hspace=.83,wspace=.38)
ax=[f.add_subplot(gs[0,i]) for i in range(2)]
sv=read('matched_distance');st=read('loss_stress')
for a0,ttl in zip(ax,['A   Extra energy use','B   Substitute travel']):
    a0.set_title(ttl,pad=10);a0.axhline(0,c=muted,lw=.9);a0.grid(axis='y',lw=.45,color=grey);a0.set_axisbelow(True)
for c,col,lab in [('width45',teal,'Common exit risk'),('planned',amber,'Planned service')]:
    y=st.query("curve==@c and path=='SPS' and g=='MidCase' and 10000<annual<11000")
    z=np.polyfit(y.pen,y.net,1);xx=np.arange(0,61);ax[0].plot(xx,np.polyval(z,xx),color=col,lw=2.2,ls='-' if c=='width45' else '--',label=lab)
    ax[0].plot(-z[1]/z[0],0,'o',color=col,ms=5)
for r,col in [(1,navy),(.75,teal),(.5,amber)]:
    y=sv.query("d==1 and path=='SPS' and curve=='width45' and rho==@r")
    ax[1].plot(y.b,y.net,lw=2.1,color=col,ls={1:'-',.75:'--',.5:'-.'}[r],label='Risk × '+format(r,'.2g'))
for a0,xl in zip(ax,['Battery-equivalent loss (Wh/km)','Additional burden (g CO₂e/km)']):
    a0.set_xlabel(xl,fontsize=9.25);a0.set_ylim(-338,270);a0.legend(frameon=False,fontsize=9.0,loc='lower left',borderaxespad=.1,labelspacing=.28);a0.tick_params(length=0,pad=4,labelsize=9.3)
ax[0].set_ylabel('Saving from waiting (kg CO₂e)',fontsize=9.3);
c=f.add_subplot(gs[1,0])
z=pd.read_csv(P/'validation/results/joint_frontiers.csv')
xx=z.km_year.to_numpy(); yy=z.limit_50_g_km.to_numpy(); top=z.limit_zero_g_km.to_numpy()
c.set_title('C   Decision limits at 201 km',pad=10)
c.fill_between(xx,0,yy,color='#d8ebe8',lw=0)
c.fill_between(xx,yy,top,color='#f9ebd2',lw=0)
c.plot(xx,top,color=navy,lw=1.7,ls='--',label='Zero saving')
c.plot(xx,yy,color=teal,lw=1.9,label='50 kg saving')
c.set(xlim=(6000,18000),ylim=(0,145),xticks=[6000,10000,14000,18000],yticks=[0,40,80,120])
c.set_xticklabels(['6,000','10,000','14,000','18,000'])
c.tick_params(length=0,pad=4)
c.set_xlabel('Annual travel (km)',fontsize=9.3)
c.set_ylabel('Premium (g CO₂e/km)',fontsize=9.3)
c.plot(10729.496448,50,'o',mec='white',ms=6,color=navy)
c.annotate('10,729 km, 50 g/km',xy=(10729.496448,50),xytext=(7050,9),fontsize=8.7,
           arrowprops=dict(arrowstyle='-',color=navy,lw=.9))
c.legend(loc='upper right',frameon=False,fontsize=8.7,labelspacing=.2)
d=f.add_subplot(gs[1,1])
d.set_title('D   Lowest saving by scenario set',pad=10)
d.set_xlim(-.54,3.57);d.set_ylim(-129,100)
d.set_xticks([0,1,2,3],['201 km\n2025','201 km\n2035','400 km\n2025','400 km\n+ plan'])
d.tick_params(length=0,pad=4,labelsize=9)
d.set_ylabel('Saving (kg CO₂e)',fontsize=9.3)
d.axhline(0,color=muted,lw=.9)
d.axhline(50,color=grey,ls=':',lw=1,zorder=0)
u=pd.read_csv(P/'validation/results/bounds_summary.csv')
for aidx,((distance,subset),co) in enumerate(zip(u.groupby('km_per_year'),[teal,amber])):
    vals=list(subset.sort_values(['route_km','year']).minimum_lower_bound_kg.values)
    plan=pd.read_csv(P/'inference/scope.csv')
    vals.append(plan[(plan.scope=='combined') & np.isclose(plan.annual_km,distance)].minimum_kg.item())
    bg=d.bar(np.arange(4)+(.193 if aidx else -.193),vals,width=.34,color=co,label=f'{distance:,.0f} km')
    d.bar_label(bg,labels=[f'{v:.0f}'.replace('-','−') for v in vals],padding=1,fontsize=8.2)
d.legend(loc='upper center',bbox_to_anchor=(.48,-.30),frameon=False,ncol=2,fontsize=8.5,columnspacing=.7,handlelength=1.1)
save(f,4)
s=read('factor_effects').sort_values('total').tail(8);names=dict(annual='Annual distance',curve='Withdrawal schedule',pen='Extra energy use',b='Substitute burden',rho='Exit multiplier',path='Production pathway',reuse='Vehicle reuse',k='Capacity decline')
f,ax=plt.subplots(figsize=(6.34,3.46))
w=np.arange(len(s));ax.barh(w,s.total,color='#C8E4DF',edgecolor=teal,hatch='///',lw=.5,height=.65,label='Total, including interactions');ax.barh(w,s['first'],color=navy,height=.32,label='First order')
for j,v in enumerate(s.total):ax.text(v+.005,j,f'{v:.1%}',va='center',fontsize=9.3)
ax.set(yticks=w,yticklabels=[names[x] for x in s.input],xlim=(0,.41),xticks=[0,.1,.2,.3,.4]);ax.xaxis.set_major_formatter(PercentFormatter(1,0));ax.tick_params(length=0,pad=4,labelsize=9.3)
ax.legend(loc='upper center',bbox_to_anchor=(.5,1.17),frameon=False,ncol=2,fontsize=9.3);ax.set_xlabel('Eight largest total shares among 15 inputs',fontsize=9.3)
effects=pd.read_csv(P/'validation/results/variance_components.csv')
multi=1-effects.loc[effects.order==1,'share'].sum()
pair=effects.loc[effects.term=='annual x pen','share'].item()
ax.text(-.33,-.27,f'Interactions explain {multi:.2%} of variance, including {pair:.2%} from distance × extra use.',
        transform=ax.transAxes,fontsize=9.4)
save(f,5)

sub=P/'field_checks/results'
cars=pd.read_csv(sub/'vehicle_profiles.csv')
packs=pd.read_csv(sub/'pack_retention.csv')
cut=pd.read_csv(sub/'route_screen.csv').query("route==400 and resistance_ratio==1 and design=='rated' and threshold_shift==0").iloc[0].required_fraction*100
f=plt.figure(figsize=(7.28,5.36))
gs=f.add_gridspec(2,2,height_ratios=[2.45,1.78],hspace=.75,wspace=.33)
a,b=f.add_subplot(gs[0,0]),f.add_subplot(gs[0,1])
years=[2019,2020,2021]
v=cars[['share_rated_'+str(y) for y in years]].to_numpy()*100
for ax in (a,b):
    ax.grid(axis='y',lw=.5,color=grey);ax.set_axisbelow(True)
    ax.axhline(cut,color=amber,lw=1.2,ls='--',zorder=2)
a.set_title('A   Charge proxy (% of rated Ah)',pad=10)
a.plot(years,v.T,color='#97aeb8',lw=.75,alpha=.8)
a.plot(years,np.median(v,axis=0),'o-',lw=2.2,color=teal)
for x,y in zip(years,np.median(v,axis=0)):a.text(x,y+2.2,f'{y:.1f}',ha='center',color=teal,weight='bold',bbox=dict(fc='white',ec='none',pad=.7))
a.set_xticks(years);a.set_xlabel('August–October');a.set_xlim(2018.73,2021.26)
a.set_ylim(min(74,v.min()-1),max(98,v.max()+1))
b.set_title('B   Three-hour energy (% of initial)',pad=10)
for col,c,m,ls in zip(packs.columns[1:],[navy,teal,'#705794','#596671'],['o','s','^','D'],['-','-.',':','--']):
    b.plot(packs.miles/1000,packs[col]*100,marker=m,c=c,ls=ls,lw=1.45,ms=4,mfc='white',label=col.split('_')[1])
b.set_xlabel('Distance (thousand miles)');b.set_xticks(range(0,51,10))
b.legend(ncol=2,frameon=False,loc='lower left',handlelength=1.7,fontsize=9.3,columnspacing=1)
c=f.add_subplot(gs[1,:])
c.set_title('C   Retrospective screen and mean saving for 20 cars (kg CO₂e)',pad=7)
c.set_xlim(-162,348);c.set_ylim(-.6,3.6);c.axis('off')
g=pd.read_csv(P/'additional/rq1_capacity.csv').query("shift_pp==0").set_index('method')
for y,profile,label,color in [(3,'fixed','Fixed loss (1.5 pp)',navy),(2,'common_mean','Mean loss (6.75 pp)',amber),(1,'individual','Individual losses',teal),(0,'common_median','Median loss (7.16 pp)',muted)]:
    row=g.loc[profile]
    c.text(-162,y,label,va='center',fontsize=9.3)
    c.barh(y,row.avg_kg,height=.55,color=color)
    c.text(row.avg_kg+6,y,f'{row.avg_kg:.0f}',va='center',weight='bold',color=color)
    c.text(348,y,f'{row.passes:.0f}/{row.n:.0f} wait',ha='right',va='center',fontsize=9.3)
diff=pd.read_csv(P/'validation/results/season_windows.csv').iloc[0]
c.text(-162,-1.04,f'{int(diff.changed)} of 20 decisions differed. Mean only {int(diff.mean_only)}   •   Both {int(diff.both)}   •   Individual only {int(diff.individual_only)}   •   Neither {int(diff.neither)}',fontsize=9.3,color=navy,weight='bold')
save(f,3)
