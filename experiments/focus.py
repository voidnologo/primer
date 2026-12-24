import json,os,subprocess,sys,time,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,'/home/claude/primer/tools')
from test_primer_sync import two_machines
root=Path(tempfile.mkdtemp()); a,_=two_machines(root); T='/home/claude/primer/tools/primer_lesson.py'
env={**os.environ,'XDG_CACHE_HOME':str(root/'c')}
def send(*s): r=subprocess.run([sys.executable,T,'--data-dir',str(a),'--session','one','send',json.dumps(list(s)),'--timeout','0'],capture_output=True,text=True,env=env); assert r.returncode in(0,75),r
s=subprocess.Popen([sys.executable,T,'--data-dir',str(a),'--session','one','serve','--domain','rpg','--title','T'],stdout=subprocess.PIPE,text=True,env=env); u=s.stdout.readline().split()[1]
stop=lambda n:{"type":"stop","id":f"s{n}","prompt":f"Question {n}?"}; say={"type":"say","text":"Text"}
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); er=[]; pg.on('pageerror',lambda e:er.append(str(e))); pg.goto(u)
    foc=lambda:pg.evaluate("document.activeElement.id"); val=lambda:pg.locator('#reply').input_value()
    def ok(n,c): print('ok  ' if c else 'FAIL',n)
    send(say,stop(1)); pg.get_by_text('Question 1?').wait_for(); ok('cursor in box at first question',foc()=='reply')
    pg.keyboard.type('one'); pg.keyboard.press('Enter'); pg.locator('.reply').wait_for(); ok('box empty and focused after Enter',foc()=='reply' and val()=='')
    pg.keyboard.type('ear'); pg.keyboard.press('Enter'); time.sleep(.3); ok('Enter while thinking sends nothing',pg.locator('.reply').count()==1 and val()=='ear')
    send(say,stop(2)); pg.get_by_text('Question 2?').wait_for(); pg.keyboard.type('ly'); ok('early typing kept',val()=='early')
    time.sleep(.6); pg.reload(); pg.get_by_text('Question 2?').wait_for(); time.sleep(.4); ok('early typing saved as draft',val()=='early' and foc()=='reply')
    pg.locator('button').click(); pg.wait_for_function("document.querySelectorAll('.reply').length==2"); ok('focused after clicking Send',foc()=='reply')
    pg.locator('#title').click(); ok('(clicked away)',foc()!='reply'); send(say,stop(3)); pg.get_by_text('Question 3?').wait_for(); ok('cursor returns after clicking away',foc()=='reply' and val()=='')
    print('errors',er)
s.terminate(); s.wait()
