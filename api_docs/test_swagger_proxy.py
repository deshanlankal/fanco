"""Live tests of the local Swagger helper: all documented routes and request boundaries."""
import json,threading,time
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from datetime import datetime,timezone,timedelta
from pathlib import Path
import requests
from jsonschema import Draft202012Validator,FormatChecker
from serve_swagger import Handler
ROOT=Path(__file__).resolve().parent
class Quiet(Handler):
 def log_message(self,*args):pass

def main():
 spec=json.loads((ROOT/'openapi.json').read_text())
 server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base=f'http://127.0.0.1:{server.server_port}'
 def check(item):
  path,config=item;start=time.monotonic()
  response=requests.get(base+path,params=config['get']['x-primary-test-query'],timeout=75)
  result={'path':path,'status':response.status_code,'seconds':round(time.monotonic()-start,3)}
  try:
   assert response.status_code==200,response.text[:500]
   key=config['get']['responses']['200']['content']['application/json']['schema']['$ref'].split('/')[-1]
   body=response.json();Draft202012Validator(spec['components']['schemas'][key],format_checker=FormatChecker()).validate(body)
   assert response.headers['Content-Type'].startswith('application/json')
   result['passed']=True
   result['row_count']=len(body['data']) if isinstance(body.get('data'),list) else None
  except Exception as exc:result.update(passed=False,error=str(exc)[:1000])
  print(path,result,flush=True);return result
 try:
  with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(check,spec['paths'].items()))
  checks={
   'unknown_route_rejected':requests.get(base+'/api/not-documented',timeout=10).status_code==404,
   'cross_origin_rejected':requests.get(base+'/api/metadata/latest-year',headers={'Origin':'https://example.com'},timeout=10).status_code==403,
   'writes_rejected':requests.post(base+'/api/metadata/latest-year',timeout=10).status_code==405,
   'foreign_host_rejected':requests.get(base+'/api/metadata/latest-year',headers={'Host':'example.com'},timeout=10).status_code==403,
   'helper_status':requests.get(base+'/__swagger_proxy_status',timeout=10).json()=={'ready':True},
  }
  error=requests.get(base+'/api/actual-system-dispatch',params={'from':'invalid','to':'2026-11-14T18:29:59.999Z','dateAggregation':'15min'},timeout=75)
  checks['upstream_error_preserved']=error.status_code==400 and error.json().get('status')==400
  report={'tested_at':datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat(),'results':results,'boundary_checks':checks}
  (ROOT/'proxy_test_results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
  assert all(x['passed'] for x in results) and all(checks.values()),report
  print('PASS: 22 live proxied routes and all helper boundary/error checks.')
 finally:server.shutdown();server.server_close()
if __name__=='__main__':main()
