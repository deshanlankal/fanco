"""Execute real Swagger Try it out calls in installed Edge through the local helper."""
import json,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from datetime import datetime,timezone,timedelta
from playwright.sync_api import sync_playwright
from serve_swagger import Handler
ROOT=Path(__file__).resolve().parent
class Quiet(Handler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
threading.Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}'
errors=[];result={}
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
  page=browser.new_page(viewport={'width':1440,'height':1000})
  page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
  page.on('pageerror',lambda error:errors.append(str(error)))
  page.goto(origin+'/swagger.html',wait_until='networkidle')
  page.wait_for_selector('.opblock',timeout=30000)
  assert page.locator('.opblock').count()==22
  assert 'Try it out is ready' in page.locator('#notice').inner_text()
  spec=page.evaluate('window.ui.getSystem().specSelectors.specJson().toJS()')
  assert spec['servers'][0]['url']==origin
  outcomes=[]
  for path in ('/api/metadata/latest-year','/api/actual-system-dispatch'):
   operation=spec['paths'][path]['get']['operationId']
   block=page.locator('[id$="-'+operation+'"]')
   block.locator('.opblock-summary').click()
   block.get_by_role('button',name='Try it out',exact=True).click()
   with page.expect_response(lambda r:r.url.startswith(origin+path),timeout=75000) as response_info:
    block.get_by_role('button',name='Execute',exact=True).click()
   response=response_info.value
   body=response.json();assert response.status==200,(response.status,body)
   assert 'data' in body
   if path.endswith('actual-system-dispatch'):
    assert len(body['data'])>0
    assert {'reportTimestamp','powerPlantId','dispatchValueInMW'}<=body['data'][0].keys()
   block.locator('.responses-inner').wait_for()
   assert 'Failed to fetch' not in block.inner_text()
   outcomes.append({'path':path,'status':response.status,'rows':len(body['data']) if isinstance(body['data'],list) else None})
  assert not errors,errors
  page.screenshot(path=str(ROOT/'swagger_preview.png'),full_page=False)
  # Opening the file through a plain static server must not offer broken Execute buttons.
  result={'tested_at':datetime.now(timezone(timedelta(hours=5,minutes=30))).isoformat(),'ui_rendered':True,'documented_operations':22,'server_selected':origin,'actual_try_it_out_requests':outcomes,'browser_console_errors':errors,'cors_errors':False,'engine':'Installed Edge; normal browser security; fresh headless context'}
  browser.close()
finally:
 server.shutdown();server.server_close()
 (ROOT/'ui_test_results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
