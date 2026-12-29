"""Build the unofficial spec from discovery snapshots, never from validation responses."""
import json,re,copy
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import defaultdict
import yaml
from openapi_spec_validator import validate
ROOT=Path(__file__).resolve().parent
UNIT_NOTES={
 'dispatchValueInMW':'Reported plant power in MW. Negative values are allowed (for example, storage charging).',
 'powerInMw':'Scheduled plant power in MW; null was observed for daily aggregation.',
 'dailyTotalEnergyInMwh':'Energy in MWh; null was observed in 15-minute scheduled responses.',
 'availableCapacityInMwh':'Original upstream name preserved. Its capacity-unit semantics are ambiguous; do not silently relabel or convert.',
 'netGenerationInGwh':'Reported net energy in GWh.',
 'capacityCostInMnSlr':'Capacity cost in millions of Sri Lankan rupees, as indicated by the source field name.',
 'energyCostInSlrPerKwh':'Energy cost in Sri Lankan rupees per kWh, as indicated by the source field name.',
 'powerPlantId':'Join to metadata/power-plants using id; metadata IDs are not necessarily unique.',
 'powerComplexId':'Join to metadata/power-plant-complexes using id. This spelling differs from powerPlantComplexId in tariff data.',
 'reportTimeStamp':'Source spelling/capitalization preserved. UTC timestamp in observed scheduled-dispatch data.',
 'reportTimestamp':'UTC timestamp in observed actual-dispatch data.',
 'reportDate':'Source reporting date encoded as a timestamp; reporting dates do not always lie inside the requested UTC interval.',
 'timestamp':'Source timestamp. Some reservoir responses contain an empty string.',
 'energyTypeSlug':'Source fuel/category key. Categories may explicitly identify estimated solar or mini-hydro.',
 'totalForecastedDemandInGwh':'Forecast energy in GWh, not actual power demand in MW.',
}

def infer(values,field=''):
 nonnull=[v for v in values if v is not None]
 if not nonnull:
  return {'description':UNIT_NOTES.get(field,'')+' Only null observed; non-null type is unverified.','x-observed-null-only':True}
 kinds=set('boolean' if isinstance(v,bool) else 'number' if isinstance(v,(int,float)) else 'string' if isinstance(v,str) else 'array' if isinstance(v,list) else 'object' for v in nonnull)
 if len(kinds)>1:
  out={'anyOf':[infer([v for v in values if v is not None and ('boolean' if isinstance(v,bool) else 'number' if isinstance(v,(int,float)) else 'string' if isinstance(v,str) else 'array' if isinstance(v,list) else 'object')==k],field) for k in sorted(kinds)]}
  if len(nonnull)!=len(values):out['anyOf'].append({'type':'null'})
  return out
 kind=next(iter(kinds));out={'type':[kind,'null'] if len(nonnull)!=len(values) else kind}
 if kind=='object':
  keys=set().union(*(v.keys() for v in nonnull))
  out['properties']={k:infer([v[k] for v in nonnull if k in v],k) for k in sorted(keys)}
  required=set.intersection(*(set(v) for v in nonnull))
  if required:out['required']=sorted(required)
  out['additionalProperties']=True
 elif kind=='array':
  items=[a for v in nonnull for a in v]
  out['items']=infer(items) if items else {'description':'No elements observed; item structure is unverified.'}
  if not items:out['x-empty-only-observed']=True
 elif kind=='string' and all(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z',s) for s in nonnull):out['format']='date-time'
 if field in UNIT_NOTES:out['description']=UNIT_NOTES[field]
 return out

def clipped(v):
 if isinstance(v,list):return [clipped(a) for a in v[:2]]
 if isinstance(v,dict):return {k:clipped(a) for k,a in v.items()}
 return v


def main():
 observations=json.loads((ROOT/'discovery.json').read_text())
 groups=defaultdict(list)
 for r in observations:groups[r['path']].append(r)
 description='''Unofficial, observation-based documentation for the public PUCSL dashboard. Not published or endorsed by PUCSL. Only observed GET routes are included; discovery does not establish that these are every upstream route.

All documented operations were requested without authentication, cookies or API keys. No credentials are required for the tested requests; this is an observation, not a permanent access policy.

Use the tested query examples. Parameter required=true means the documented client contract requires it; server-side validation/defaults were not assumed. Only successful, tested aggregation values are enumerated per endpoint. Unknown query parameters, limits and retention policies are not documented as guarantees.

Responses can contain JSON despite Content-Type: text/html. Clients should parse the JSON payload and check the HTTP status. Null is missing/unknown, never assumed zero. Preserve original field names and timestamps. UTC Z timestamps convert to Sri Lanka local time by adding 05:30. For a local day use 18:30Z on the previous UTC date through 18:29:59.999Z on the requested UTC date.

MW is power, MWh/GWh are energy. The observed generation routes provide plant observations, not independently reported total actual demand or peak demand. Forecast demand is a forecast, not a measured load. Estimated generation and BESS can be present. Do not claim real-time updates from 15-minute resolution alone.

The server did not send Access-Control-Allow-Origin on tested localhost-origin requests. Direct browser requests are blocked by upstream CORS. Run the bundled serve_swagger.py helper and open its HTTP address to use Try it out. The local UI sends requests through that helper; these exported specs retain the original upstream server URL.

Schemas describe discovery samples, not an official guaranteed contract. Required response fields were present in every sampled object. Additional fields are permitted. Fields observed only as null and arrays observed only empty remain explicitly unverified. The separate live test report states exact coverage and upstream failures. A seven-day actual-dispatch request returned HTTP 500 during discovery; request one local day at a time if a large request fails. No hard date-window limit has been established.'''
 spec={'openapi':'3.1.0','jsonSchemaDialect':'https://json-schema.org/draft/2020-12/schema','info':{'title':'PUCSL Public Dashboard API (Unofficial)','version':'1.0.0','description':description},'servers':[{'url':'https://gendata.pucsl.gov.lk','description':'Existing upstream website; not a local API'}],'security':[],'tags':[{'name':t} for t in ['Generation','Metadata','Reservoirs','Tariffs','Forecasts','Emissions','Grid']],'paths':{},'components':{'schemas':{}},'externalDocs':{'url':'https://gendata.pucsl.gov.lk/generation-profile','description':'Public dashboard used for discovery'},'x-generated-at':datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat()}
 for path,rows in groups.items():
  success=[r for r in rows if r.get('status')==200 and 'body' in r]
  if not success:continue
  # Prefer a nonempty historical window where the most recent window is empty.
  def size(r):
   d=r.get('body',{}).get('data') if isinstance(r.get('body'),dict) else None
   return len(d) if isinstance(d,(dict,list)) else 1
  chosen=next((r for r in success if size(r)>0),success[0])
  parameters=[]
  for name,value in chosen['params'].items():
   schema={'type':'string'}
   desc='Start of the requested range as ISO 8601 UTC. Use tested examples; exact filtering semantics can vary by route.' if name=='from' else 'End of the requested range as ISO 8601 UTC. Examples use the final millisecond of the local period.'
   if name in ('from','to'):schema['format']='date-time'
   else:
    schema['enum']=sorted({r['params'][name] for r in success if name in r['params']})
    desc='Only successfully tested values are listed. These are backend tokens, not the dashboard labels 1D / 1M / 1Y.'
   parameters.append({'in':'query','name':name,'required':True,'description':desc,'schema':schema,'example':value})
  key=''.join(a.capitalize() for a in re.findall('[a-zA-Z0-9]+',path))+'Response'
  spec['components']['schemas'][key]=infer([r['body'] for r in success])
  # Both content types were observed for public API JSON across routes and HAR.
  media={m:{'schema':{'$ref':'#/components/schemas/'+key},'example':clipped(chosen['body'])} for m in ['application/json','text/html']}
  op={'operationId':'get_'+re.sub('[^a-zA-Z0-9]+','_',path).strip('_'),'summary':rows[0]['title'],'tags':[rows[0]['tag']],'description':'Observed public GET endpoint. Examples below come from live responses; arrays are shortened for readability.\n\n'+('Only empty arrays observed for data; the item schema is unverified.' if all(size(r)==0 for r in success) else 'Nonempty data observed for at least one tested window.'),'parameters':parameters,'responses':{'200':{'description':'Observed JSON response. The Content-Type can be application/json or incorrectly text/html. Empty arrays/null measurements are valid observed results.','content':media},'default':{'description':'Undocumented upstream error or access change. No invented error schema/status is promised.'}},'x-tested-queries':[{'params':r['params'],'status':r['status'],'row_count':size(r),'content_type':r.get('content_type')} for r in rows],'x-primary-test-query':chosen['params'],'x-discovery-source':'User-supplied HAR and public dashboard JavaScript service module.'}
  if any(r.get('status')==500 for r in rows):op['responses']['500']={'description':'Observed for a seven-day dispatch query; body was plain Internal Server Error. The server has not published an error contract.','content':{'text/plain':{'schema':{'type':'string'},'example':'Internal Server Error'}}}
  spec['paths'][path]={'get':op}
 # Document actual observed invalid-input responses without inventing them for other routes.
 if (ROOT/'test_results.json').exists():
  results=json.loads((ROOT/'test_results.json').read_text())['results']
  probes=[r for r in results if r['kind']=='negative']
  if (ROOT/'input_probe_history.json').exists():
   history=json.loads((ROOT/'input_probe_history.json').read_text())
   probes += [{'params':p['params'],'http_status':p['http_status'],'response_preview':p.get('body')} for p in history.get('earlier_run',[])]
  operation=spec['paths']['/api/actual-system-dispatch']['get']
  operation['x-observed-input-probes']=[{'params':r['params'],'http_status':r.get('http_status'),'body':r.get('response_preview')} for r in probes]
  for code in (400,500):
   bodies=[r['response_preview'] for r in probes if r.get('http_status')==code and isinstance(r.get('response_preview'),dict)]
   if bodies:
    response=operation['responses'].setdefault(str(code),{'description':'Observed upstream invalid-input response; not a promised universal error contract.','content':{}})
    response.setdefault('content',{})['application/json']={'schema':infer(bodies),'examples':{'observed'+str(i):{'value':v} for i,v in enumerate(bodies,1)}}
 operation=spec['paths']['/api/actual-system-dispatch']['get']
 operation['description']+=' All six aggregation tokens were accepted in live tests. The statistical meaning of non-15min aggregation has not been independently verified; use 15min for raw dispatch analysis. A null dispatch value denotes a missing source measurement.'
 operation['description']+=' Omitting dateAggregation returned HTTP 500 in one run and HTTP 200 in another; always supply it explicitly. Historical input probe outcomes are preserved in input_probe_history.json.'
 spec.pop('jsonSchemaDialect',None)  # Swagger UI supports the default OpenAPI 3.1 dialect.
 validate(spec)
 (ROOT/'openapi.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
 (ROOT/'openapi.yaml').write_text(yaml.safe_dump(spec,sort_keys=False,allow_unicode=True),encoding='utf-8')
 html=(ROOT/'swagger.template.html').read_text(encoding='utf-8-sig')
 (ROOT/'swagger.html').write_text(html.replace('__SPEC__',json.dumps(spec).replace('</','<\\/')),encoding='utf-8')
 print('Validated OpenAPI 3.1:',len(spec['paths']),'GET operations')

if __name__=='__main__':main()
