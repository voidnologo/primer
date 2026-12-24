import sys,json,pathlib
D=pathlib.Path('/home/claude/tests')
CSS=":root{--bg:#fff;--ink:#1b2110;--mut:#5d6350;--line:#d5d9c9;--act:#4b2a86;--act-ink:#fff;--root:#f2a65a;--other:#8fc7d6;--mine:#ece7f6}body{margin:0;font:16px system-ui;color:var(--ink)}"
def frame(code):
    csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:"
    esc=lambda s:s.replace('</script','<\\/script')
    return f"<!doctype html><meta charset=utf-8><meta http-equiv=Content-Security-Policy content=\"{csp}\"><style>{CSS}</style><div id=root></div><script>{esc((D/'out/runtime.js').read_text())}</script><script>{esc(code)}</script>"
def host(code,props):
    return f"""<!doctype html><meta charset=utf-8><title>host</title><style>{CSS}body{{max-width:820px;margin:auto}}iframe{{width:100%;border:0;display:block}}</style><p id=clock>0</p><div id=slot></div><script>
const secret='TOKEN-123';window.log=[];let n=0;setInterval(()=>clock.textContent=++n,50);
const f=document.createElement('iframe');f.setAttribute('sandbox','allow-scripts');f.srcdoc={json.dumps(frame(code)).replace('</','<\\/')};
const send=m=>f.contentWindow.postMessage(m,'*');
addEventListener('message',e=>{{if(e.source!==f.contentWindow||!e.data?.primer)return;log.push(e.data);if(e.data.type==='ready')send({{type:'props',props:{json.dumps(props)}}});if(e.data.type==='size')f.style.height=Math.min(1200,e.data.height)+'px'}});
slot.append(f);window.kill=()=>f.remove();window.ping=()=>send({{type:'ping'}})</script>"""
