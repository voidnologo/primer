import json,os,signal,subprocess,sys,time,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
T='/home/claude/primer/tools/primer_present.py'; D=Path('/tmp/e2e/data/lessons/bass'); shutil.rmtree('/tmp/e2e/data',ignore_errors=True)
L=str(D/'2026-12-23-octave.lesson.jsonl'); env={**os.environ,'XDG_CACHE_HOME':'/tmp/e2e/cache'}
def serve():
    p=subprocess.Popen([sys.executable,T,'serve','--lesson',L,'--title','Finding the octave on a bass'],stdout=subprocess.PIPE,text=True,env=env); return p,p.stdout.readline().strip()
def tool(*a): return subprocess.run([sys.executable,T,*a],capture_output=True,text=True,env=env)
def send(*e): r=tool('send',json.dumps(e),'--timeout','0'); assert r.returncode in(0,75),r.stderr
neck={"type":"fretboard","id":"neck","title":"Four-string bass, lowest string at the bottom","strings":["G","D","A","E"],"tuning":[43,38,33,28],"frets":7,"marks":[{"string":3,"fret":3,"label":"Root"}]}
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':1280,'height':800}); er=[]
    s,url=serve(); pg=c.new_page(); pg.on('pageerror',lambda e:er.append(str(e))); pg.on('console',lambda m:'picture' in m.text and er.append(m.text)); pg.goto(url)
    send({"type":"say","text":"Here is the [root G](root) on the lowest string. Each fret is one semitone, and each string is five above the one below."},{"type":"show_figure","blank":True,"spec":neck,"held":{"answer":[{"string":1,"fret":5,"label":"Octave"}]},"note":"The octave of the G at the third fret of the E string is the G at the fifth fret of the D string: two strings over, two frets up."},{"type":"ask","id":"a1","kind":"predict","figure":"neck","prompt":"Where is the [next G up](other)?"})
    pg.locator('.stage [aria-label="D string, fret 4"]').click(); pg.get_by_role('button',name='Lock in my guess').click(); pg.locator('.me').wait_for()
    send({"type":"reveal","figure":"neck"},{"type":"working","title":"Semitones from root to octave","lines":[["+10","two strings over, five each"],["+2","two frets up"]],"result":["12","one [octave](other)"]},{"type":"ask","id":"a2","kind":"explain","prompt":"Your root is C, third fret of the A string. Where is its octave?"})
    pg.locator('#reply').fill('Two strings over, so the G str'); time.sleep(.3)
    print('BEFORE: beats',pg.locator('.log > *').count())
    os.kill(s.pid,signal.SIGKILL); s.wait(); pg.get_by_text('Disconnected').wait_for(); pg.screenshot(path='/tmp/e2e/lost.png')
    pg.get_by_role('button',name='Send').click(); pg.get_by_text('Your answer is still here').wait_for(); print('send while down keeps text:',pg.locator('#reply').input_value()); pg.close()
    print('--- status for a fresh session'); print(tool('status','--lesson',L).stdout)
    s,url=serve(); pg=c.new_page(); pg.on('pageerror',lambda e:er.append(str(e))); pg.on('console',lambda m:'picture' in m.text and er.append(m.text)); pg.goto(url); pg.locator('.me').wait_for(); time.sleep(.4)
    print('AFTER: beats',pg.locator('.log > *').count(),'| draft:',pg.locator('#reply').input_value(),'| guess ring kept:',pg.locator('.stage .fig circle[stroke-dasharray]').count()); pg.screenshot(path='/tmp/e2e/resumed.png')
    pg.locator('#reply').fill('G string, fifth fret: same shape.'); pg.keyboard.press('Enter'); pg.locator('.me').nth(1).wait_for()
    send({"type":"say","text":"Right. The **shape** never changes."},{"type":"show_figure","spec":{**neck,"id":"shape","title":"Slide the shape","slide":True,"answer":[{"string":1,"fret":5,"label":"Octave"}]},"note":"The same two-over, two-up shape gives the octave wherever the root sits on the E or A string."},{"type":"show_figure","note":"Rolling two d20 and keeping the higher helps most when you need an 11, where it adds 25 points. It adds under 5 points when you need a 2 or a 20.","spec":{"type":"advantage","id":"adv","title":"Change the target number","known":"Roll one die","asked":"Roll two, keep the higher","knownPct":50,"explore":True}},{"type":"show_figure","note":"A mountain 5 km high needs a root 28 km deep, 5.6 km for each km of height.","spec":{"type":"isostasy","id":"root","title":"Change the height and watch the root","block":"Crust","fluid":"Mantle","thickness":35,"height":5,"maxHeight":8,"depthRange":45,"ratio":5.6,"explore":True}},{"type":"recap","items":["The octave is two strings over and two frets up."]})
    x=tool('export','--lesson',L).stdout; print(x[:900]); s.kill(); s.wait(); f=next(l for l in x.splitlines() if l.startswith('page: '))[6:]
    c2=b.new_context(viewport={'width':900,'height':800},offline=True); r=c2.new_page(); r.on('pageerror',lambda e:er.append(str(e))); r.on('console',lambda m:m.type in('error','warning') and er.append(m.text)); req=[]; r.on('request',lambda q:req.append(q.url[:60]))
    r.goto(f); r.get_by_text('What to keep').wait_for(); r.locator('input[type=range]').first.fill('1'); time.sleep(.5)
    r.screenshot(path='/tmp/e2e/review.png',full_page=True); r.pdf(path='/tmp/e2e/review.pdf',print_background=True); print('review requests:',[q for q in req if not q.startswith('data:')],'slider works:',r.get_by_text('root G♯').count())
    ph=b.new_context(viewport={'width':390,'height':844},color_scheme='dark').new_page(); ph.goto(f); ph.get_by_text('What to keep').wait_for(); ph.screenshot(path='/tmp/e2e/phone.png',full_page=True); print('phone width',ph.evaluate('document.documentElement.scrollWidth'))
    print('errors',[e for e in er if 'ERR_CONNECTION' not in e])
for x in sorted(D.rglob('*')): print(x.name,x.stat().st_size)
