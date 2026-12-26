"""Rebuild the charging session and registration summaries. No files are extracted to disk from the RAR archives."""
from pathlib import Path
import io,hashlib,json,sys,zipfile,urllib.request,shutil
import numpy as np, pandas as pd
from lxml import etree as ET
import libarchive
base=Path(__file__).resolve().parent
raw=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'raw'
raw.mkdir(exist_ok=True,parents=True)
inputs=base/'inputs'
manifest=json.loads((base/'sources.json').read_text())
def get(name):
 path=raw/name
 info=manifest[name]
 if not path.exists() and '--download' in sys.argv:
  with urllib.request.urlopen(info['url'],timeout=180) as f,path.open('xb') as out:shutil.copyfileobj(f,out)
 if hashlib.sha256(path.read_bytes()).hexdigest()!=info['sha256']:raise ValueError('Source mismatch: '+name)
 return path

def uk():
 with zipfile.ZipFile(get('veh1111.ods')) as z:
  root=ET.fromstring(z.read('content.xml'))
 ns=root.nsmap
 t=root.xpath('//table:table[@table:name="VEH1111"]',namespaces=ns)[0]
 records=[]
 for r in t.findall('.//{*}table-row'):
  line=[]
  for c in r:
   value=c.get('{'+ns['office']+'}value',''.join(c.itertext()))
   repeat=int(c.get('{'+ns['table']+'}number-columns-repeated',1))
   line.extend([value]*min(repeat,150))
  if line and line[0].startswith('Geography'):header=line
  if len(line)<6 or line[0] not in ['Great Britain','United Kingdom'] or line[3:5]!=['Cars','BATTERY ELECTRIC']:continue
  assert line[2]=='Thousands'
  year=int(line[1][:4])
  for cohort in range(2008,year+1):
   v=line[header.index(str(cohort))]
   if v.startswith('['):continue
   records.append((line[0],year,cohort,year-cohort,round(float(v)*1000)))
 x=pd.DataFrame(records,columns=['region','observation_year','first_use','gap','licensed_cars'])
 assert not x.duplicated(['region','observation_year','first_use']).any()
 x.to_csv(inputs/'registrations.csv',index=False)

def sessions(i):
 with libarchive.file_reader(str(get(f'{i}.rar'))) as archive:
  entry=next(iter(archive))
  assert entry.pathname.lower().endswith('.csv') and entry.size < 110000000
  data=io.BytesIO(b''.join(entry.get_blocks()))
 df=pd.read_csv(data,usecols=[1,2,3,4,7,8])
 df.columns=['stamp','soc','volts','amps','hot','cold']
 df=df.sort_values('stamp',kind='stable')
 stamps=df.stamp.to_numpy(np.int64)
 # Parse calendar dates once per day and add HHMMSS.
 days,inv=np.unique(stamps//1000000,return_inverse=True)
 date=pd.to_datetime(days.astype(str),format='%Y%m%d').to_numpy('datetime64[s]').astype(np.int64)
 times=date[inv]+(stamps//10000%100)*3600+(stamps//100%100)*60+stamps%100
 soc=df.soc.to_numpy(float);amps=-df.amps.to_numpy(float);volts=df.volts.to_numpy(float)
 temp=(df.hot.to_numpy(float)+df.cold.to_numpy(float))/2
 assert np.all(np.diff(times)>=0)
 cuts=np.r_[0,1+np.flatnonzero(np.diff(times)>10),len(times)]
 good=np.isfinite(soc+amps+volts+temp)
 out=[]
 for left,right in zip(cuts[:-1],cuts[1:]):
  if right-left<100: continue
  sl=slice(left,right); s=soc[sl]; t=times[sl]; a=amps[sl]; v=volts[sl]
  if not good[sl].all() or not (0<=s[0]<s[-1]<=100) or s[-1]-s[0]<30-1e-8:continue
  dt=np.diff(t);ds=np.diff(s)
  if dt.min()<=0 or ds.min() < -.1000001 or ds.max()>2.0000001:continue
  # Trapezoidal current and pack-side charging energy, normalized by the reported SoC increment.
  energy=a*v/1000
  ah=(a[1:]+a[:-1])*dt/7200
  kwh=(energy[1:]+energy[:-1])*dt/7200
  span=(s[-1]-s[0])/100
  if ah.sum()<=0 or kwh.sum()<=0:continue
  fixed=np.nan
  if s[0]<=30 and s[-1]>=80 and ds.min()>=0:
   # At a plateau, use the first reading at that SoC for both endpoints.
   unique,ix=np.unique(s,return_index=True)
   lo,hi=np.interp([30,80],unique,np.r_[0.,ah.cumsum()][ix])
   fixed=(hi-lo)/.5
  out.append([i,int(stamps[left])//10**8,right-left,t[-1]-t[0],s[0],s[-1],temp[sl].mean(),ah.sum()/span,kwh.sum()/span,fixed])
 meta=[i,len(df),len(cuts)-1,stamps[0]//10**8,stamps[-1]//10**8,len(out)]
 print(meta,flush=True)
 return out,meta

if __name__=='__main__':
 uk()
 data=[];meta=[]
 for i in range(1,21):
  rows,summary=sessions(i)
  data.extend(rows);meta.append(summary)
 pd.DataFrame(meta,columns=['id','rows','sessions','first','last','qualifying_30pp']).to_csv(inputs/'session_flow.csv',index=False)
 pd.DataFrame(data,columns=['id','stamp','n','seconds','start','end','temp','capacity_Ah','charge_kWh','fixed_Ah']).to_csv(inputs/'sessions.csv',index=False,float_format='%.10g')
