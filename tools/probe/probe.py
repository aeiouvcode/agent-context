#!/usr/bin/env python3
"""Keyboard census probe: visible named focusables at load, then real Tab walk.
Usage: probe.py --url URL --width W --height H [--settle S] [--maxtabs N] [--json]
Reports in the census's terms: focusables (visible, focusable elements), named (of those,
with a non-empty accessible name), and the Tab stop sequence with each stop's name.
"""
import argparse,json,os,subprocess,sys,time,urllib.request,websocket

def start_chrome(port):
    prof=f'/tmp/cdpprof-{port}'
    p=subprocess.Popen(['google-chrome','--headless=new',f'--remote-debugging-port={port}',
        f'--user-data-dir={prof}','--no-sandbox','--hide-scrollbars',
        '--disable-dev-shm-usage','--no-first-run','--disable-extensions',
        '--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','about:blank'],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            urllib.request.urlopen(f'http://127.0.0.1:{port}/json/version',timeout=1); return p
        except Exception: time.sleep(0.15)
    raise SystemExit('chrome did not start')

class CDP:
    def __init__(self,port):
        tabs=json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json'))
        page=[t for t in tabs if t['type']=='page'][0]
        self.ws=websocket.create_connection(page['webSocketDebuggerUrl'],max_size=200*1024*1024,timeout=90)
        self.i=0
    def send(self,method,params=None):
        self.i+=1; mid=self.i
        self.ws.send(json.dumps({'id':mid,'method':method,'params':params or {}}))
        while True:
            m=json.loads(self.ws.recv())
            if m.get('id')==mid:
                if 'error' in m: raise RuntimeError(f"{method}: {m['error']}")
                return m.get('result',{})
    def ev(self,expr,awaitp=False):
        r=self.send('Runtime.evaluate',{'expression':expr,'returnByValue':True,'awaitPromise':awaitp,'userGesture':True})
        return r.get('result',{}).get('value')

ENUM = r"""
(() => {
  const sel = 'a[href],button,input,select,textarea,[tabindex],[role=button],[role=link],[role=switch],[role=checkbox],canvas,summary,audio[controls],video[controls]';
  const out = [];
  const vis = el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    if (cs.clipPath && cs.clipPath !== 'none' && r.width <= 1) return false;
    return true;
  };
  const name = el => {
    const al = el.getAttribute('aria-label');
    if (al && al.trim()) return al.trim();
    const lb = el.getAttribute('aria-labelledby');
    if (lb) { const t = lb.split(/\s+/).map(id => (document.getElementById(id)||{}).textContent||'').join(' ').trim(); if (t) return t; }
    const t = (el.innerText || el.textContent || '').trim();
    if (t) return t.replace(/\s+/g,' ').slice(0,80);
    const ti = el.getAttribute('title'); if (ti && ti.trim()) return ti.trim();
    const alt = el.getAttribute('alt'); if (alt && alt.trim()) return alt.trim();
    if (el.value && typeof el.value === 'string' && el.value.trim()) return el.value.trim().slice(0,80);
    const id = el.id;
    if (id) { const l = document.querySelector('label[for="'+CSS.escape(id)+'"]'); if (l) { const lt=(l.innerText||'').trim(); if (lt) return lt.replace(/\s+/g,' ').slice(0,80); } }
    const p = el.closest('label'); if (p) { const pt=(p.innerText||'').trim(); if (pt) return pt.replace(/\s+/g,' ').slice(0,80); }
    const ph = el.getAttribute('placeholder'); if (ph && ph.trim()) return ph.trim();
    return '';
  };
  const tabbable = el => {
    if (el.disabled) return false;
    if (el.closest('[aria-hidden="true"]')) return false;
    const ti = el.getAttribute('tabindex');
    if (ti !== null) return parseInt(ti,10) >= 0;
    return ['A','BUTTON','INPUT','SELECT','TEXTAREA','SUMMARY'].includes(el.tagName) ||
           el.hasAttribute('contenteditable');
  };
  document.querySelectorAll(sel).forEach((el, i) => {
    const v = vis(el);
    out.push({
      i, tag: el.tagName.toLowerCase(), id: el.id || '', cls: (el.className && el.className.toString ? el.className.toString().slice(0,60) : ''),
      role: el.getAttribute('role') || '', tabindex: el.getAttribute('tabindex'),
      visible: v, tabbable: v && tabbable(el), name: v ? name(el) : '', ariaHidden: !!el.closest('[aria-hidden="true"]'),
      rect: (() => { const r = el.getBoundingClientRect(); return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; })()
    });
  });
  return out;
})()
"""

FOCUSED = r"""
(() => { const el=document.activeElement; if(!el||el===document.body) return {tag:'body',name:'',id:''};
  const nm = el.getAttribute('aria-label') || (el.innerText||el.textContent||'').trim().slice(0,80) || el.getAttribute('title') || '';
  return {tag:el.tagName.toLowerCase(), id:el.id||'', name:nm.replace(/\s+/g,' '), cls:(el.className&&el.className.toString?el.className.toString().slice(0,60):''),
          outline:getComputedStyle(el).outlineStyle+' '+getComputedStyle(el).outlineWidth+' '+getComputedStyle(el).outlineColor,
          boxShadow:getComputedStyle(el).boxShadow.slice(0,60), borderColor:getComputedStyle(el).borderColor};
})()
"""

def press_tab(c):
    for t in ('rawKeyDown','keyDown','keyUp'):
        c.send('Input.dispatchKeyEvent',{'type':t,'key':'Tab','code':'Tab','windowsVirtualKeyCode':9,
            'nativeVirtualKeyCode':9,'modifiers':0})
    time.sleep(0.12)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--url',required=True); ap.add_argument('--width',type=int,default=390)
    ap.add_argument('--height',type=int,default=844); ap.add_argument('--settle',type=float,default=3.2)
    ap.add_argument('--maxtabs',type=int,default=30); ap.add_argument('--port',type=int,default=9333)
    ap.add_argument('--json',action='store_true'); ap.add_argument('--shot',default=None)
    a=ap.parse_args()
    p=start_chrome(a.port)
    try:
        c=CDP(a.port)
        c.send('Page.enable'); c.send('Runtime.enable')
        c.send('Emulation.setDeviceMetricsOverride',{'width':a.width,'height':a.height,'deviceScaleFactor':1,'mobile':False})
        c.send('Page.bringToFront')
        c.send('Page.navigate',{'url':a.url})
        time.sleep(a.settle)
        # give the document focus so key events land in it (headless starts unfocused)
        c.send('Input.dispatchMouseEvent',{'type':'mousePressed','x':2,'y':2,'button':'left','clickCount':1})
        c.send('Input.dispatchMouseEvent',{'type':'mouseReleased','x':2,'y':2,'button':'left','clickCount':1})
        time.sleep(0.2)
        try: c.ev('document.fonts && document.fonts.ready',awaitp=True)
        except Exception: pass
        time.sleep(0.4)
        els=c.ev(ENUM) or []
        stops=[]
        seen_hash=None
        for n in range(a.maxtabs):
            press_tab(c)
            f=c.ev(FOCUSED)
            stops.append(f)
            if f.get('tag')=='body': break
        res={'url':a.url,'width':a.width,'height':a.height,'settle':a.settle,
             'focusables':[e for e in els if e['tabbable']],
             'named_count':len([e for e in els if e['tabbable'] and e['name'].strip()]),
             'stops':stops,
             'stop_count':len([s for s in stops if s.get('tag')!='body']),
             'distinct_names':sorted({s['name'] for s in stops if s.get('tag')!='body' and s.get('name','').strip()})}
        if a.shot:
            r=c.send('Page.captureScreenshot',{'format':'png'})
            import base64; open(a.shot,'wb').write(base64.b64decode(r['data']))
        print(json.dumps(res,indent=1))
    finally:
        p.terminate()

if __name__=='__main__': main()
