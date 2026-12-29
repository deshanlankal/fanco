"""Discovery snapshots: read-only public requests; no cookies, keys, or credentials."""
import json,re,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import requests
ROOT=Path(__file__).resolve().parent
BASE='https://gendata.pucsl.gov.lk'
DAY={'from':'2026-11-13T18:30:00.000Z','to':'2026-11-14T18:29:59.999Z'}
MONTH={'from':'2026-09-30T18:30:00.000Z','to':'2026-10-31T18:29:59.999Z'}
YEAR={'from':'2025-12-31T18:30:00.000Z','to':'2026-12-31T18:29:59.999Z'}
CONFIG=[
 ('/api/actual-system-dispatch','Actual plant dispatch','Generation',dict(DAY,dateAggregation='15min')),
 ('/api/daily-generation-statistics','Daily plant generation','Generation',dict(DAY,dateAggregation='day')),
 ('/api/day-ahead-dispatch','Scheduled plant dispatch','Generation',dict(DAY,dateAggregation='15min')),
 ('/api/monthly-review-report/generation-data','Monthly review generation','Generation',dict(MONTH,dateAggregation='month')),
 ('/api/metadata/power-plants','Power plants and fuel categories','Metadata',{}),
 ('/api/metadata/power-plant-complexes','Plant complexes','Metadata',{}),
 ('/api/metadata/latest-year','Latest available review year','Metadata',{}),
 ('/api/metadata/plant-capacities','Plant capacities','Metadata',MONTH),
 ('/api/reservoir/storage-rainfall','Reservoir storage and rainfall','Reservoirs',dict(DAY,dateAggregation='day')),
 ('/api/reservoir/inflow','Reservoir releases and energy','Reservoirs',DAY),
 ('/api/daily-inflow','Daily system inflow','Reservoirs',dict(DAY,dateAggregation='day')),
 ('/api/system-unserved-energy','System unserved energy','Generation',DAY),
 ('/api/emission-monitoring-by-plant','Plant emission monitoring','Emissions',dict(MONTH,dateAggregation='month')),
 ('/api/bulk-supply-tariff/capacity','Capacity cost','Tariffs',dict(MONTH,dateAggregation='month')),
 ('/api/bulk-supply-tariff/energy','Energy cost','Tariffs',dict(MONTH,dateAggregation='month')),
 ('/api/station-data/locations','Grid station locations','Grid',{}),
 ('/api/station-data/lines','Grid line connections','Grid',{}),
 ('/api/monthly-rolling-12-months-forecast-by-zone','Zonal rolling forecast','Forecasts',YEAR),
]
for route,title in [('/api/total-energy-dispatch-forecast/','Energy dispatch forecast'),('/api/fuel-consumption-monthly-rolling-12-months-forecast/','Fuel consumption forecast')]:
 for scenario in ('average','dry'):CONFIG.append((route+scenario,title+' ('+scenario+')','Forecasts',YEAR))
OLD_YEAR={'from':'2022-12-31T18:30:00.000Z','to':'2023-12-31T18:29:59.999Z'}
EXTRA_CASES=[
 ('/api/monthly-review-report/generation-data','2023 yearly review','Generation',dict(OLD_YEAR,dateAggregation='year')),
 ('/api/reservoir/inflow','2023 reservoir window','Reservoirs',OLD_YEAR),
 ('/api/emission-monitoring-by-plant','2023 emissions window','Emissions',dict(OLD_YEAR,dateAggregation='month')),
 ('/api/actual-system-dispatch','Screenshot week','Generation',{'from':'2026-11-08T18:30:00.000Z','to':'2026-11-15T18:29:59.999Z','dateAggregation':'15min'}),
 ('/api/day-ahead-dispatch','Daily scheduled dispatch','Generation',dict(DAY,dateAggregation='day')),
 ('/api/monthly-review-report/generation-data','2023 monthly review','Generation',{'from':'2022-12-31T18:30:00.000Z','to':'2023-01-31T18:29:59.999Z','dateAggregation':'month'}),
]
EXTRA_CASES += [(r,t+' (2023 window)',g,OLD_YEAR) for r,t,g,p in CONFIG if 'forecast/' in r or 'forecast-by-zone' in r]
EXTRA_CASES += [('/api/actual-system-dispatch','Actual dispatch '+a,'Generation',dict(DAY,dateAggregation=a)) for a in ('1min','30min','day','month','year')]
EXTRA_CASES += [('/api/actual-system-dispatch','Missing-data day','Generation',{'from':'2026-11-14T18:30:00.000Z','to':'2026-11-15T18:29:59.999Z','dateAggregation':'15min'})]

def fetch(case):
 route,title,tag,params=case
 result=dict(path=route,title=title,tag=tag,params=params,requested_at=datetime.now(timezone.utc).isoformat())
 for attempt in range(2):
  try:
   start=time.monotonic()
   r=requests.get(BASE+route,params=params,headers={'User-Agent':'PUCSL-Public-API-Documentation/1.0','Origin':'http://localhost:8080'},timeout=45)
   result.update(status=r.status_code,url=r.url,elapsed_seconds=round(time.monotonic()-start,3),content_type=r.headers.get('Content-Type',''),cors=r.headers.get('Access-Control-Allow-Origin'),attempts=attempt+1)
   try:result['body']=r.json()
   except ValueError:result['body_text']=r.text[:2000]
   print(route,r.status_code,'rows',len(result.get('body',{}).get('data',[])) if isinstance(result.get('body'),dict) and isinstance(result['body'].get('data'),list) else '-',flush=True)
   return result
  except requests.RequestException as e:result['transport_error']=str(e)
 print(route,'TRANSPORT ERROR',flush=True)
 return result

if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(fetch,CONFIG+EXTRA_CASES))
 (ROOT/'discovery.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
 print('Saved',len(results),'endpoint observations')
