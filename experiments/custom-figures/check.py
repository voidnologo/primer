import json,re,sys; sys.path.insert(0,'.')
import host,time
from playwright.sync_api import sync_playwright
spec=json.load(open('los.json')); m=spec['map']; R=spec['radius']
def vis(x,y):
    n=set()
    for ty in range(len(m)):
        for tx in range(len(m[0])):
            if (tx-x)**2+(ty-y)**2>R*R: continue
            cx,cy=x,y;dx,dy=abs(tx-x),-abs(ty-y);sx=1 if x<tx else -1;sy=1 if y<ty else -1;e=dx+dy;ok=True
            while (cx,cy)!=(tx,ty):
                if (cx,cy)!=(x,y) and m[cy][cx]=='#': ok=False;break
                e2=2*e
                if e2>=dy:e+=dy;cx+=sx
                if e2<=dx:e+=dx;cy+=sy
            if ok:n.add((tx,ty))
    return n
open('h.html','w').write(host.host(open('los.js').read(),{'spec':spec,'blank':False,'guess':None,'locked':False}))
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':820,'height':760},device_scale_factor=1.5); pg.goto('file:///home/claude/tests/h.html'); f=pg.frame_locator('iframe'); f.locator('svg').first.wait_for(); time.sleep(.5)
    x,y=spec['start']; v=vis(x,y); fl=sum(m[b][a]=='.' for a,b in v); print('expected visible: all',len(v),'floor only',fl); print('shown:',re.findall(r'[^.\n]*\d+[^.\n]*visible[^.\n]*|visible[^\n]*\d+',f.locator('body').inner_text()))
    print('errors',[l for l in pg.evaluate('log') if l['type']=='error'],'guesses sent',sum(l['type']=='guess' for l in pg.evaluate('log')))
    pg.screenshot(path='los-check.png')
