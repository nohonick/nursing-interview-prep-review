"""QA the generated static pages, then smoke-test real user flows in Chrome."""
import base64
from functools import partial
import http.server
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from urllib.parse import urlsplit
import urllib.request
import xml.etree.ElementTree as ET
import websocket

ROOT = Path(__file__).resolve().parent
SITE = Path(os.environ.get('NIP_BUILD', ROOT / 'build')).resolve()
QA = Path(os.environ.get('NIP_QA_DIR', ROOT / '.qa')).resolve()
QA.mkdir(parents=True, exist_ok=True)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.headings=0; self.descriptions=[]; self.links=[]; self.robots=[]; self.title='';self.in_title=False
    def handle_starttag(self, t, attrs):
        a=dict(attrs)
        if t=='h1': self.headings+=1
        if t=='title': self.in_title=True
        if t=='meta' and a.get('name')=='description': self.descriptions.append(a['content'])
        if t=='meta' and a.get('name')=='robots': self.robots.append(a['content'])
        if t=='a' and 'href' in a: self.links.append(a['href'])
    def handle_data(self,d):
        if self.in_title:self.title+=d
    def handle_endtag(self,t):
        if t=='title': self.in_title=False


parsed=[]
for p in SITE.rglob('*.html'):
    a=Page(); a.feed(p.read_text()); parsed.append((p,a))
    assert a.headings==1 and len(a.descriptions)==1 and a.title, p
    assert len(a.robots)==1 and 'noindex' in a.robots[0],p
    for h in a.links:
        if h.startswith('/'):
            path=urlsplit(h).path.lstrip('/')
            assert (SITE/path/'index.html').exists() if h.split('?')[0].endswith('/') else (SITE/path).exists(), (p,h)
assert len(parsed)==len({p.title for _,p in parsed})==len({p.descriptions[0] for _,p in parsed})==35
sitemap=[urlsplit(i.text).path for i in ET.parse(SITE/'sitemap.xml').getroot().iter() if i.tag.endswith('}loc')]
assert len(sitemap)==len(set(sitemap))==33
assert all((SITE/u.lstrip('/')/'index.html').exists() for u in sitemap) and '/hospital-profile/' not in sitemap
assert 'Disallow: /' in (SITE/'robots.txt').read_text() and 'noindex' in (SITE/'_headers').read_text()
assert not (SITE/'hero-illustration.svg').exists() and 'hero-illustration.svg' not in (SITE/'site.css').read_text()
assert len(list((SITE/'photos').glob('*.webp')))==5 and 'Pexels License' in (SITE/'sources/index.html').read_text()
assert all(not any(term in p.read_text().lower() for term in ('interview tomorrow','prep brief')) for p,_ in parsed)
assert set(json.loads((SITE/'catalog.json').read_text())) == {'facilities','roles','asOf'}


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass


server=http.server.ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(SITE)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
with tempfile.TemporaryDirectory() as tmp:
    proc=subprocess.Popen([os.environ.get('CHROME_BIN','google-chrome-stable'),'--headless=new','--no-sandbox','--disable-dev-shm-usage','--remote-debugging-port=0','--remote-allow-origins=*','--user-data-dir='+tmp,'about:blank'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        f=Path(tmp,'DevToolsActivePort'); end=time.monotonic()+10
        while not f.exists() and time.monotonic()<end: time.sleep(.05)
        port=f.read_text().splitlines()[0]; tab=json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json'))[0]
        ws=websocket.create_connection(tab['webSocketDebuggerUrl'],timeout=6); seq=0
        def call(method,**args):
            global seq
            seq+=1; ws.send(json.dumps({'id':seq,'method':method,'params':args})); n=seq
            while True:
                v=json.loads(ws.recv())
                if v.get('id')==n:
                    if 'error' in v: raise RuntimeError(v)
                    return v.get('result',{})
        def js(code):
            d=call('Runtime.evaluate',expression=code,returnByValue=True,awaitPromise=True)
            if 'exceptionDetails' in d: raise RuntimeError(d['exceptionDetails'])
            return d['result'].get('value')
        def wait(code):
            end=time.monotonic()+7
            while time.monotonic()<end:
                try:
                    if js(code): return
                except RuntimeError as exc:
                    if 'Inspected target navigated' not in str(exc) and 'Cannot find context with specified id' not in str(exc): raise
                time.sleep(.07)
            raise AssertionError(code)
        def show(path):
            url=base+path; call('Page.navigate',url=url)
            wait('location.href === '+json.dumps(url)+' && !!document.querySelector("main h1")')
        def save(name):
            call('Runtime.evaluate',expression='document.fonts.ready',awaitPromise=True)
            (QA/(name+'.png')).write_bytes(base64.b64decode(call('Page.captureScreenshot',format='png')['data']))
        samples=[('/','home'),('/roles/critical-care-nurse/','icu'),('/hospitals/','coverage'),('/hospitals/cedars-sinai-medical-center/registered-nurse/','employer'),('/switches/med-surg-to-icu/','switch'),('/get-ready/','brief-start'),('/story-bank/','story'),('/mock-interview/','mock'),('/about/','about')]
        for width,height in ((320,850),(390,900),(1320,900)):
            call('Emulation.setDeviceMetricsOverride',width=width,height=height,deviceScaleFactor=1,mobile=False)
            for route,label in samples:
                show(route); assert js('document.documentElement.scrollWidth <= innerWidth+1'), (width,route)
                if label in ('home','brief-start','coverage','about') and width in (390,1320):save(f'beta-{label}-{width}')
        show('/hospitals/'); wait('document.querySelector("#state").options.length>1')
        assert not js('performance.getEntriesByName(location.origin+"/catalog.json").length'), 'Registry should load only on search'
        js('document.querySelector("#query").value="Cedars";document.querySelector("#hospital-filter").requestSubmit();true');wait('!![...document.querySelectorAll("#results a")].find(x=>x.href.includes("cedars-sinai-medical-center"))')
        assert js('document.querySelector("#results").innerText.includes("Sourced RN guide")')
        js('let e=document.querySelector("#query");e.value="Mayo";e.dispatchEvent(new Event("input"));true');wait('document.querySelector("#results").innerText.includes("Registry record only")')
        show('/hospital-profile/?id=050625');wait('document.querySelector("h1").textContent.includes("Cedars")')
        # Start as someone with no prior brief or stories.
        show('/'); assert js('Object.keys(localStorage).length===0')
        js('document.querySelector(".hero-panel a.btn").click();true');wait('location.pathname==="/get-ready/" && !document.querySelector("#brief-build").disabled')
        js('document.querySelector("#brief-employer").value="050625";document.querySelector("#brief-form").requestSubmit();true');
        wait('document.querySelector("#brief-heading").textContent==="Registered Nurse"')
        assert js('document.querySelectorAll(".brief-question").length===5 && document.querySelector("#brief-sheet").innerText.includes("Cedars-Sinai Medical Center")')
        q0=js('document.querySelector(".brief-question").textContent');
        js('let link=[...document.querySelectorAll("#brief-export a")].find(a=>a.href.includes("story-bank"));link.click();true');wait('location.pathname==="/story-bank/" && !!document.querySelector("#story-list p")')
        js('document.querySelector("#story-label").value="Test handoff";document.querySelector("#story-context").value="Class simulation used two teams.";document.querySelector("#story-action").value="Asked what the next group knew.";document.querySelector("#story-result").value="The team clarified the next step.";document.querySelector("#story-form").requestSubmit();true');wait('document.querySelector("#story-list").innerText.includes("Test handoff")')
        call('Page.reload');wait('document.querySelector("#story-list").innerText.includes("Test handoff")')
        js('document.querySelector("[data-edit]").click();document.querySelector("#story-label").value="Clearer practice handoff";document.querySelector("#story-form").requestSubmit();true');wait('document.querySelector("#story-list").innerText.includes("Clearer practice handoff")')
        js('document.querySelector(".return-to-brief").click();true');wait('!!document.querySelector("#brief-copy") && document.querySelector(".brief-story-summary").innerText.includes("Clearer practice handoff")')
        # Auto-match a saved teamwork story and explicitly pin it to one question.
        js('let p=document.querySelectorAll("select[data-match]")[1];p.value=p.options[2].value;p.dispatchEvent(new Event("change"));true')
        wait('document.querySelector(".brief-story-summary").textContent.includes("Class simulation")');
        save('beta-brief-filled-1320')
        js('document.querySelector("#brief-mock").click();true');wait('location.pathname==="/mock-interview/" && !document.querySelector("#mock-start").disabled')
        assert js('!document.querySelector("#mock-from-brief").hidden && document.querySelector("#mock-role").disabled')
        js('document.querySelector("#mock-form").requestSubmit();true');wait('document.querySelector("#mock-progress").innerText.includes("Question 1 of 5")')
        assert js('document.querySelector("#mock-question").textContent')==q0
        js('document.querySelector("#mock-pause").click();true');assert js('document.querySelector("#mock-pause").textContent==="Resume timer"')
        js('document.querySelector("#mock-pause").click();true');assert js('document.querySelector("#mock-pause").textContent==="Pause timer"');save('beta-mock-linked-1320')
        for i in range(4):js('document.querySelector("#mock-next").click();true');wait(f'document.querySelector("#mock-progress").textContent.includes("Question {i+2} of 5")')
        js('document.querySelector("#mock-next").click();true');wait('!document.querySelector("#mock-done").hidden')
        js('document.querySelector("#mock-note").value="Open with my action and then give the outcome.";document.querySelector("#mock-reflection").requestSubmit();true');wait('document.querySelector("#mock-save-status").textContent.includes("Saved to your interview notes")')
        js('document.querySelector("#mock-brief-return a").click();true');wait('location.pathname==="/get-ready/" && document.querySelector("#brief-sheet")?.innerText.includes("Open with my action")')
        # Real async clipboard in Chrome on the localhost secure context, followed by real PDF print CSS.
        call('Browser.grantPermissions',origin=base,permissions=['clipboardReadWrite','clipboardSanitizedWrite'])
        call('Page.bringToFront')
        x,y=js('const b=document.querySelector("#brief-copy");b.scrollIntoView({block:"center"});const r=b.getBoundingClientRect();[r.x+r.width/2,r.y+r.height/2]')
        call('Input.dispatchMouseEvent',type='mousePressed',x=x,y=y,button='left',clickCount=1)
        call('Input.dispatchMouseEvent',type='mouseReleased',x=x,y=y,button='left',clickCount=1)
        wait('document.querySelector("#brief-copy-status").textContent==="Interview notes copied."')
        clip=js('navigator.clipboard.readText()');assert all(x in clip for x in (q0,'Clearer practice handoff','Cedars-Sinai Medical Center','Open with my action'))
        save('beta-copy-confirmed-1320')
        pdf=call('Page.printToPDF',printBackground=True,preferCSSPageSize=True)
        (QA/'beta-sample-print.pdf').write_bytes(base64.b64decode(pdf['data']))
        call('Emulation.setDeviceMetricsOverride',width=390,height=900,deviceScaleFactor=1,mobile=False)
        js('document.querySelector("#brief-heading").scrollIntoView();true');save('beta-brief-mobile-390')
        # A different role and stage must not be a title-only edit and cannot inherit employer facts.
        show('/get-ready/?role=critical-care-nurse&stage=switch');wait('!document.querySelector("#brief-build").disabled')
        js('document.querySelector("#brief-form").requestSubmit();true');wait('document.querySelector("#brief-heading").textContent==="Critical Care Nurse"')
        assert js('document.querySelector(".brief-question").textContent')!=q0
        assert js('document.querySelector("#brief-sheet").innerText.includes("high-acuity workflow") && !document.querySelector("#brief-sheet").innerText.includes("Cedars-Sinai")')
        show('/practice/?role=registered-nurse');wait('document.querySelector("#practice-out").innerText.includes("6 practice questions")')
        show('/story-bank/');wait('document.querySelector("#story-list").innerText.includes("Clearer practice handoff")')
        js('window.confirm=()=>true;document.querySelector("#story-clear").click();true');wait('document.querySelector("#story-list").innerText.includes("No examples saved")')
        print('PASS: 35 HTML pages, 33 sitemap URLs, clean links, noindex; nine routes at three widths. Fresh visitor: choose role/stage/employer, build brief, edit and match a story, rehearse exact five, save note back, copy to clipboard, print to PDF. Distinct second role brief, lazy registry and honest guide labels.')
    finally:
        proc.terminate();proc.communicate(timeout=8);server.shutdown()
