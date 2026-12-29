"""Independent live regression tests against frozen openapi.json, plus input probes.
Run: python api_docs/test_api.py. Rebuild schemas only after manually reviewing drift.
Deps: requests jsonschema openapi-spec-validator
"""
import json,time,re
from pathlib import Path
from datetime import datetime,timezone,timedelta
from concurrent.futures import ThreadPoolExecutor
import requests
from jsonschema import Draft202012Validator,FormatChecker
from openapi_spec_validator import validate
ROOT=Path(__file__).resolve().parent
BASE='https://gendata.pucsl.gov.lk'

def execute(case,spec):
 path,params,kind=case
 out=dict(path=path,params=params,kind=kind,started_at=datetime.now(timezone.utc).isoformat())
 for attempt in range(2):
  try:
   t=time.monotonic();r=requests.get(BASE+path,params=params,headers={'User-Agent':'PUCSL-Public-API-Contract-Test/1.0','Origin':'http://localhost:8080'},timeout=45)
   out.update(http_status=r.status_code,seconds=round(time.monotonic()-t,3),url=r.url,attempts=attempt+1,content_type=r.headers.get('Content-Type',''),allow_origin=r.headers.get('Access-Control-Allow-Origin'))
   try:body=r.json();out['json_parsed']=True
   except ValueError:body=None;out['json_parsed']=False
   errors=[]
   if kind=='negative':
    out['result']='observed';out['response_preview']=body if body is not None and len(r.content)<2000 else r.text[:500]
   elif r.status_code!=200:
    out['result']='upstream_failure';out['response_preview']=r.text[:500]
   elif body is None:
    out['result']='failed';errors.append('HTTP 200 body is not JSON')
   else:
    schema_ref=spec['paths'][path]['get']['responses']['200']['content']['application/json']['schema']['$ref']
    schema=spec['components']['schemas'][schema_ref.split('/')[-1]]
    for error in Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(body):
     errors.append(str(list(error.absolute_path))+': '+error.message)
     if len(errors)>=10:break
    out['schema_valid']=not errors
    data=body.get('data') if isinstance(body,dict) else None
    out['row_count']=len(data) if isinstance(data,list) else None
    out['body_sha256']=__import__('hashlib').sha256(r.content).hexdigest()
    if path=='/api/actual-system-dispatch' and isinstance(data,list):
     keys=[(x.get('reportTimestamp'),x.get('powerPlantId')) for x in data]
     if len(keys)!=len(set(keys)):errors.append('Duplicate (reportTimestamp,powerPlantId)')
     start=datetime.fromisoformat(params['from'].replace('Z','+00:00'));end=datetime.fromisoformat(params['to'].replace('Z','+00:00'))
     minutes={'1min':1,'15min':15,'30min':30}.get(params.get('dateAggregation'))
     if minutes:
      if any(not start<=datetime.fromisoformat(x['reportTimestamp'].replace('Z','+00:00'))<=end for x in data):errors.append('Dispatch timestamp outside requested bounds')
      if any(datetime.fromisoformat(x['reportTimestamp'].replace('Z','+00:00')).minute%minutes for x in data):errors.append('Dispatch not on the requested minute boundary')
    if path=='/api/metadata/power-plants' and isinstance(data,list):
     out['duplicate_metadata_ids']=sorted({x['id'] for x in data if sum(y['id']==x['id'] for y in data)>1})
    if data is not None:
     def counts(v):
      if isinstance(v,dict):return sum(counts(a) for a in v.values())
      if isinstance(v,list):return sum(counts(a) for a in v)
      return int(v is None)
     out['null_values']=counts(data)
    out['result']='failed' if errors else 'passed'
   if errors:out['errors']=errors
   # Save held-out bodies so the contract validation is reproducible offline.
   if kind!='negative' and body is not None:
    fixture=ROOT/'verification_responses'/(__import__('hashlib').sha256(out['url'].encode()).hexdigest()[:16]+'.json')
    fixture.write_text(json.dumps(body,indent=2),encoding='utf-8');out['response_file']=str(fixture.relative_to(ROOT))
   print(kind,path,out['result'],r.status_code,flush=True)
   return out
  except requests.RequestException as e:out['transport_error']=str(e)
 out['result']='transport_failure';print(path,'transport_failure',flush=True);return out


def main():
 spec=json.loads((ROOT/'openapi.json').read_text());validate(spec)
 (ROOT/'verification_responses').mkdir(exist_ok=True)
 cases=[];seen=set()
 for path,item in spec['paths'].items():
  op=item['get'];primary=op['x-primary-test-query']
  cases.append((path,primary,'primary'));seen.add((path,json.dumps(primary,sort_keys=True)))
  for row in op['x-tested-queries']:
   key=(path,json.dumps(row['params'],sort_keys=True))
   if key in seen:continue
   seen.add(key);cases.append((path,row['params'],'variant' if row['status']==200 else 'large_window'))
 q=dict(spec['paths']['/api/actual-system-dispatch']['get']['x-primary-test-query'])
 # Keep the primary request to one day even if a larger window worked at discovery.
 q={'from':'2026-11-13T18:30:00.000Z','to':'2026-11-14T18:29:59.999Z','dateAggregation':'15min'}
 negative=[{k:v for k,v in q.items() if k!=missing} for missing in ('from','to','dateAggregation')]
 negative += [dict(q,dateAggregation='invalid'),dict(q,**{'from':'not-a-date'}),dict(q,**{'from':q['to'],'to':q['from']})]
 cases += [('/api/actual-system-dispatch',p,'negative') for p in negative]
 with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda c:execute(c,spec),cases))
 summary={k:sum(r['result']==k for r in results) for k in ['passed','failed','upstream_failure','transport_failure','observed']}
 report={'tested_at':datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat(),'base_url':BASE,'openapi_valid':True,'scope':'Read-only observed endpoints. Positive schemas generated from separate discovery responses; these verification responses are new live requests. Negative tests record behavior without assuming rejection. Not exhaustive testing of unknown routes/inputs or upstream data correctness.','summary':summary,'results':results}
 (ROOT/'test_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 lines=['# PUCSL API test report','',f"Tested: {report['tested_at']}",'',report['scope'],'',f'OpenAPI 3.1 structural validation: PASS. Documented GET operations: {len(spec["paths"])}.', '',f'Results: {summary}','', '| Kind | Endpoint | HTTP | Result | Rows |','|---|---|---:|---|---:|']
 for r in results:lines.append(f"| {r['kind']} | `{r['path']}` | {r.get('http_status','—')} | {r['result']} | {r.get('row_count','—')} |")
 lines += ['', '## Interpretation','', '- Primary and variant passes mean HTTP 200, parseable JSON, and every returned record matched the frozen observed schema. They do not establish measurement accuracy or data completeness.', '- Actual dispatch checks also cover duplicate timestamp/plant keys, UTC query bounds and 15-minute alignment.', '- Negative probes are observations, not assertions that the upstream server correctly validates input. Check test_results.json for exact queries and responses.', '- Upstream errors, empty data, null-only fields, duplicate metadata IDs and absent CORS headers must not be confused with successful complete data collection.', '- Browser rendering and real cross-origin requests are tested separately in ui_test_results.json.', '', '## Observed limitations','']
 for r in results:
  if r['result'] in ('failed','upstream_failure','transport_failure'):lines.append(f"- {r['kind']} {r['path']}: {r['result']}, HTTP {r.get('http_status')}. {r.get('errors',r.get('response_preview',r.get('transport_error','')))}")
  if r.get('duplicate_metadata_ids'):lines.append(f"- Duplicate plant metadata IDs: {r['duplicate_metadata_ids']}; deduplicate deliberately when joining.")
 (ROOT/'TEST_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
 print('SUMMARY',summary)
 if any(r['result']!='passed' for r in results if r['kind']!='negative'):raise SystemExit(1)

if __name__=='__main__':main()
