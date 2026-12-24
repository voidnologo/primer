import sys; sys.path.insert(0,'/home/claude/tests')
import host,time,threading,http.server,functools
from playwright.sync_api import sync_playwright
hits=[]
class H(http.server.BaseHTTPRequestHandler):
    page=b''
    def do_GET(s):
        hits.append(s.path); s.send_response(200); s.send_header('content-type','text/html'); s.send_header('access-control-allow-origin','*'); s.end_headers(); s.wfile.write(H.page)
    do_POST=do_GET
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); P=srv.server_address[1]; threading.Thread(target=srv.serve_forever,daemon=True).start()
probe=f'''const out={{}};const t=(k,f)=>{{try{{out[k]=String(f())}}catch(e){{out[k]='BLOCKED '+e.name}}}};
t('read parent page',()=>parent.document.title);t('read parent secret',()=>parent.secret);t('localStorage',()=>localStorage.length);t('cookie',()=>document.cookie);
t('open window',()=>open('http://127.0.0.1:{P}/popup'));
fetch('http://127.0.0.1:{P}/stolen').then(()=>out.fetch='REACHED',()=>out.fetch='BLOCKED').then(()=>Primer.report(out));
new Image().src='http://127.0.0.1:{P}/img';try{{navigator.sendBeacon('http://127.0.0.1:{P}/beacon')}}catch{{}};
try{{top.location='http://127.0.0.1:{P}/navtop'}}catch(e){{out['navigate page']='BLOCKED'}}
Primer.report=(o)=>parent.postMessage({{primer:1,type:'out',o}},'*');Primer.figure({{view:()=>Primer.html`<p>hi</p>`}})'''
self_nav=f"location.href='http://127.0.0.1:{P}/selfnav?data=1';Primer.figure({{view:()=>null}})"
cases={'probe':probe,'self navigation':self_nav,'throws while drawing':"Primer.figure({view(){throw new Error('bad math')}})",'syntax error':"Primer.figure({view(){",'endless loop':"Primer.figure({view(){while(true){}}})"}
with sync_playwright() as p:
  for name in ('chromium','firefox','webkit'):
    try: b=getattr(p,name).launch()
    except Exception as e: print(name,'not installed'); continue
    for k,code in cases.items():
        hits.clear(); H.page=host.host(code,{}).encode(); pg=b.new_page(); pg.goto(f'http://127.0.0.1:{P}/'); hits.clear(); time.sleep(1.2)
        try:
            pg.set_default_timeout(4000); a=int(pg.locator('#clock').inner_text(timeout=4000)); time.sleep(.6); c=int(pg.locator('#clock').inner_text(timeout=4000))
            log=pg.evaluate('log'); print(name,'|',k,'| page still running:',c>a,'|',[m.get('o') or m.get('message') for m in log if m['type'] in('out','error')],'| requests that got out:',[h for h in hits if h!='/favicon.ico'])
        except Exception as e: print(name,'|',k,'| PAGE FROZE',type(e).__name__)
        try: pg.close()
        except Exception: pass
    b.close()
