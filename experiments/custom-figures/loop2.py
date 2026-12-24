import sys; sys.path.insert(0,'.')
import host,time,threading,http.server
from playwright.sync_api import sync_playwright
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        body=(host.frame(code) if s.path=='/frame' else PAGE).encode(); s.send_response(200); s.send_header('content-type','text/html'); s.end_headers(); s.wfile.write(body)
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); P=srv.server_address[1]
import socket
class V6(http.server.ThreadingHTTPServer): address_family=socket.AF_INET6
try: s6=V6(('::1',P),H); threading.Thread(target=s6.serve_forever,daemon=True).start()
except OSError as e: print('no ipv6',e)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--site-per-process'])
    for name,c in (('endless loop',"Primer.figure({view(){while(true){}}})"),('good figure',"Primer.figure({view:()=>Primer.html`<svg viewBox='0 0 800 90'><text y='40'>hi</text></svg>`})")):
        code=c; import re
        PAGE=host.host('',{}); PAGE=re.sub(r'f\.srcdoc=.*?;\n',f"f.src='http://localhost:{P}/frame';\n",PAGE,flags=re.S)
        pg=b.new_page(); pg.set_default_timeout(4000); pg.goto(f'http://127.0.0.1:{P}/'); time.sleep(1.5)
        try:
            a=int(pg.locator('#clock').inner_text()); time.sleep(.6); print(name,'| page still running:',int(pg.locator('#clock').inner_text())>a)
            n=pg.evaluate('log.length'); pg.evaluate('ping()'); time.sleep(.5); print('   frame answers a ping:',pg.evaluate("log.some(m=>m.type=='pong')"))
            pg.evaluate('kill()'); time.sleep(.3); a=int(pg.locator('#clock').inner_text()); time.sleep(.4); print('   after removing the frame, page still running:',int(pg.locator('#clock').inner_text())>a)
        except Exception as e: print(name,'FROZE',type(e).__name__)
    b.close()
