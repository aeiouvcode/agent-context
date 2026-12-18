import json,sys,time,subprocess
sys.path.insert(0,'.')
from probe import start_chrome, CDP, press_tab
repo=sys.argv[1]; port=int(sys.argv[2])
srv=subprocess.Popen(['python3','-m','http.server',str(port)],cwd=f'/downloads/work/{repo}',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1); p=start_chrome(port+40)
try:
    c=CDP(port+40); c.send('Page.enable'); c.send('Runtime.enable')
    c.send('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':False})
    c.send('Page.bringToFront'); c.send('Page.navigate',{'url':f'http://127.0.0.1:{port}/'}); time.sleep(13)
    rest=c.ev("(()=>{const c=document.getElementById('canvas');const s=getComputedStyle(c);return s.outlineStyle+' '+s.outlineWidth+' tab='+c.getAttribute('tabindex')})()")
    hit=None
    for i in range(4):
        press_tab(c)
        r=json.loads(c.ev("""(()=>{const c=document.getElementById('canvas');const el=document.activeElement;
          return JSON.stringify({on:el===c,fv:el.matches(':focus-visible'),outline:getComputedStyle(c).outlineStyle+' '+getComputedStyle(c).outlineWidth+' '+getComputedStyle(c).outlineColor})})()"""))
        if r['on']: hit=r; break
    print(json.dumps({'repo':repo,'rest':rest,'focus':hit}))
finally:
    p.terminate(); srv.terminate()
