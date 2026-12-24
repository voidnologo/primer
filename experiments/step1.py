import json,os,signal,subprocess,sys,time,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,'/home/claude/primer/tools'); import tempfile
from test_primer_sync import two_machines
root=Path(tempfile.mkdtemp()); a,b_=two_machines(root); T='/home/claude/primer/tools/primer_lesson.py'
def env(m): return {**os.environ,'XDG_CACHE_HOME':str(root/m)}
def tool(m,d,*x,text=None): return subprocess.run([sys.executable,T,'--data-dir',str(d),'--session',m,*x],capture_output=True,text=True,env=env(m),input=text)
def serve(m,d,*x):
    p=subprocess.Popen([sys.executable,T,'--data-dir',str(d),'--session',m,'serve',*x],stdout=subprocess.PIPE,text=True,env=env(m)); u=p.stdout.readline().split()[1]; return p,u,p.stdout.readline().split(' ',1)[1].strip()
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':390,'height':700}); er=[]; pg.on('pageerror',lambda e:er.append(str(e))); pg.on('console',lambda m:m.type=='error' and er.append(m.text))
    s,u,f=serve('one',a,'--domain','rpg','--title','Coriolis combat'); pg.goto(u)
    tool('one',a,'send',json.dumps([{"type":"say","text":"Cover <b>adds</b> to the target number."},{"type":"working","title":"Odds","lines":[["50%","first misses"]],"result":["25%","both miss"]},{"type":"stop","id":"s1","prompt":"What happens to it if you move?"}]),'--timeout','0')
    pg.locator('#reply').fill('you lose the cov'); time.sleep(.6); os.kill(s.pid,signal.SIGKILL); s.wait(); pg.get_by_text('Disconnected').wait_for(); pg.locator('button').click(); pg.get_by_text('Your reply is still here').wait_for(); print('down: text kept',pg.locator('#reply').input_value())
    s,u,_=serve('two',a,'--lesson',f); pg.goto('about:blank'); pg.goto(u); time.sleep(.6); print('drafts are per cache dir:',repr(pg.locator('#reply').input_value()))
    s.terminate(); print(s.stdout.read().strip()); s.wait()
    s,u,_=serve('mac',b_,'--lesson',f.replace(str(a),str(b_))); pg.goto('about:blank'); pg.goto(u); pg.locator('.stop').wait_for(); pg.locator('#reply').fill('You lose it.'); pg.keyboard.press('Enter'); pg.locator('.reply').wait_for(); pg.screenshot(path='/tmp/e2e/step1.png')
    print(tool('mac',b_,'wait').stdout, tool('mac',b_,'status').stdout[-160:]); s.terminate(); s.wait(); print('errors',[e for e in er if 'ERR_' not in e])
print(subprocess.run(['git','-C',str(b_),'log','--format=%s','-4'],capture_output=True,text=True).stdout)
