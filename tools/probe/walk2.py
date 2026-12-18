import json,sys,time,subprocess
sys.path.insert(0,'.')
from probe import start_chrome, CDP, press_tab
repo=sys.argv[1]; port=int(sys.argv[2]); width=int(sys.argv[3]) if len(sys.argv)>3 else 390
srv=subprocess.Popen(['python3','-m','http.server',str(port)],cwd=f'/downloads/work/{repo}',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1); p=start_chrome(port+40)
try:
    c=CDP(port+40); c.send('Page.enable'); c.send('Runtime.enable')
    c.send('Emulation.setDeviceMetricsOverride',{'width':width,'height':844,'deviceScaleFactor':1,'mobile':False})
    c.send('Page.bringToFront'); c.send('Page.navigate',{'url':f'http://127.0.0.1:{port}/'}); time.sleep(5)
    c.ev("(()=>{if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();window.__sent=document.createElement('div');window.__sent.tabIndex=-1;document.body.appendChild(window.__sent);window.__sent.focus();})()")
    time.sleep(0.3)
    stops=[]
    for i in range(12):
        press_tab(c)
        r=json.loads(c.ev("""(()=>{const el=document.activeElement;const s=getComputedStyle(el);
          return JSON.stringify({tag:el.tagName,id:el.id,name:(el.getAttribute&&el.getAttribute('aria-label'))||(el.innerText||'').trim().slice(0,30),
            outline:s.outlineStyle+' '+s.outlineWidth,shadow:s.boxShadow.slice(0,20)})})()"""))
        stops.append(r)
        if r['tag']=='BODY': break
    print(repo,width,json.dumps(stops))
finally:
    p.terminate(); srv.terminate()
