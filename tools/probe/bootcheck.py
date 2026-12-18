import json,sys,time,subprocess
sys.path.insert(0,'.')
from probe import start_chrome, CDP
repo=sys.argv[1]; port=int(sys.argv[2])
srv=subprocess.Popen(['python3','-m','http.server',str(port)],cwd=f'/downloads/work/{repo}',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1); p=start_chrome(port+40)
try:
    c=CDP(port+40); c.send('Page.enable'); c.send('Runtime.enable')
    c.send('Emulation.setDeviceMetricsOverride',{'width':390,'height':844,'deviceScaleFactor':1,'mobile':False})
    c.send('Page.bringToFront'); c.send('Page.navigate',{'url':f'http://127.0.0.1:{port}/'}); time.sleep(13)
    print(json.dumps(json.loads(c.ev("""(()=>{const c=document.getElementById('canvas');const el=document.activeElement;
      const s=getComputedStyle(c);
      return JSON.stringify({activeEl:el.tagName+'#'+el.id,canvasIsActive:el===c,
        fv:c.matches(':focus-visible'),outline:s.outlineStyle+' '+s.outlineWidth+' '+s.outlineColor})})()""")),indent=1))
finally:
    p.terminate(); srv.terminate()
