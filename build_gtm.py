"""Build the nursing interview prep review site from publishable source."""
import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent
SOURCE = DIST = ROOT
PHOTO_ORIGIN = 'https://nursing-interview-prep-review.pages.dev'
FONT_FILES = ('barlow-LICENSE.txt','barlow-latin-400-normal.woff2','barlow-latin-600-normal.woff2','lora-LICENSE.txt','lora-latin-500-normal.woff2')
BRAND = 'Nursing Interview Prep'
CHECKED = 'December 16, 2026'
ANA = 'https://www.nursingworld.org/content-hub/resources/nursing-resources/nurse-interview-tips/'
AMERICAN_NURSE = 'https://www.myamericannurse.com/evidence-based-interview-strategy-for-new-nurses/'
CMS = 'https://data.cms.gov/provider-data/dataset/xubh-q36u'
PHOTO_LICENSE = 'https://www.pexels.com/license/'


def e(x):
    return escape(str(x), quote=True)


def disk_json(path):
    return json.loads(path.read_text())


def link(url, label, style=''):
    return f'<a href="{e(url)}"{f" class={e(style)!r}" if style else ""}>{e(label)}</a>'


def action(url, label, secondary=False):
    style = 'btn btn-outline' if secondary else 'btn'
    return f'<a class="{style}" href="{e(url)}">{e(label)}</a>'


def actions(*items):
    return '<div class="actions">' + ''.join(items) + '</div>'


def photograph(name, hero=False):
    p = PHOTOS[name]
    src = f'/photos/{name}.webp'
    extras = ''
    if hero:
        extras = f' srcset="/photos/hero-nurse-small.webp 460w, {src} {p["width"]}w" sizes="(max-width: 640px) 100vw, 53vw" fetchpriority="high"'
    else:
        extras = ' loading="lazy" decoding="async"'
    return f'<img src="{src}"{extras} alt="{e(p["alt"])}" width="{p["width"]}" height="{p["height"]}">'


def photo_credits():
    return '<h2>Photography credits</h2><p>Stock photography is illustrative. The people and settings shown are not affiliated with this site or presented as specific employers. The photos are used under the '+link(PHOTO_LICENSE,'Pexels License')+'.</p><ul>'+''.join(f'<li>{link(v["source"],v["creator"]+": "+v["alt"])}</li>' for v in PHOTOS.values())+'</ul>'


def intro(eyebrow, title, desc, crumbs=(), photo=''):
    chain = ' / '.join(link(u, t) for u, t in crumbs)
    content = f'<div class="crumb">{chain}</div><div class="kicker">{e(eyebrow)}</div><h1>{e(title)}</h1><p>{e(desc)}</p>'
    if photo:
        return '<div class="wrap pagelead pagelead-photo"><div>'+content+'</div><figure>'+photograph(photo)+'</figure></div>'
    return '<div class="wrap pagelead">'+content+'</div>'


def section(content, narrow=True):
    return f'<section class="section"><div class="wrap{" narrow" if narrow else ""}">{content}</div></section>'


def grid(items):
    return '<div class="grid fixed">' + ''.join(items) + '</div>'


def card(url, title, desc, label=None):
    tag = f'<span class="pill">{e(label)}</span>' if label else ''
    return f'<a class="card cardlink" href="{e(url)}">{tag}<h3>{e(title)}</h3><p class="meta">{e(desc)}</p></a>'


def detail(label, prompt, tip):
    return f'<details><summary>{e(prompt)}<span>{e(label)} · Coaching tip</span></summary><p>{e(tip)}</p></details>'


def hint(title, body):
    return f'<aside class="hint"><strong>{e(title)}</strong><p>{e(body)}</p></aside>'


def list_of(items):
    return '<ul class="checklist">' + ''.join(f'<li>{e(x)}</li>' for x in items) + '</ul>'


def employer_url(item):
    return '/hospitals/' + item['slug'] + '/registered-nurse/'


def role_url(role):
    return '/roles/' + role['slug'] + '/'


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


class Site:
    def __init__(self, origin):
        self.origin = origin
        self.pages = {}

    def add(self, path, title, desc, section_name, html, *, searchable=True, crumbs=(), article=False, app=''):
        assert path.startswith('/') and (path.endswith('/') or path == '/404.html'), path
        assert path not in self.pages and title and desc, path
        site_url = self.origin + path
        structured = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': title,
                      'description': desc, 'url': site_url, 'isPartOf': {'@type':'WebSite','name':BRAND,'url':self.origin + '/'}}
        if article:
            structured['mainEntity'] = {'@type':'Article','headline':title,'description':desc,
                'mainEntityOfPage':site_url,'publisher':{'@type':'Organization','name':BRAND}}
        if crumbs:
            structured['breadcrumb'] = {'@type':'BreadcrumbList','itemListElement':[
                {'@type':'ListItem','position':i,'name':n,'item':self.origin+u}
                for i,(u,n) in enumerate([('/', 'Home'),*crumbs,(path,title)],1)]}
        robots = '<meta name="robots" content="noindex,nofollow,noarchive">'
        canonical = ''
        badge = '<span class="preview-label">Review preview</span>'
        nav = [('/roles/','Nursing Roles','roles'),('/hospitals/','Find a Hospital','hospitals'),('/tools/','Practice','tools')]
        nav_html = ''.join(f'<a href="{u}"'+(' aria-current="page"' if section_name==key else '')+f'>{n}</a>' for u,n,key in nav)
        brand_mark = '<svg class="mark" aria-hidden="true" viewBox="0 0 32 32" fill="none"><rect width="32" height="32" rx="7" fill="currentColor"/><path d="M7 10c4-1 7 0 9 3 2-3 5-4 9-3v12c-4-1-7 0-9 2-2-2-5-3-9-2zM16 13v11" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"/></svg>'
        script = '<script src="/brief.js" defer></script><script src="/prep.js" defer></script>' if app else ''
        self.pages[path] = (f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light"><title>{e(title)} | {BRAND}</title><meta name="description" content="{e(desc)}">{robots}{canonical}<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="{'article' if article else 'website'}"><link rel="stylesheet" href="/site.css"><link rel="stylesheet" href="/prep.css"><script type="application/ld+json">{jsonld(structured)}</script>{script}</head><body data-app="{e(app)}"><a class="skip" href="#main">Skip to content</a><header class="mast"><div class="utility"><div class="wrap"><span>Independent interview resources</span><a href="/sources/">Sources &amp; coverage</a>{badge}</div></div><div class="wrap topnav"><a class="brand" href="/">{brand_mark}<span>{BRAND}</span></a><nav aria-label="Primary">{nav_html}</nav></div></header><main id="main" tabindex="-1">{html}</main><footer><div class="wrap"><strong>{BRAND}</strong><p>Independent interview coaching. Not affiliated with any listed employer. No clinical answer keys.</p><nav aria-label="Footer"><a href="/switches/">Switch specialties</a><a href="/practice/">Question bank</a><a href="/sources/">Sources and privacy</a><a href="/about/">About &amp; review</a></nav></div></footer></body></html>''', searchable)

    def output(self, dest, photos):
        if dest.exists() and not (dest / '.nip-build').exists():
            raise SystemExit(f'Refusing to replace unmarked directory: {dest}')
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        (dest / '.nip-build').write_text('Generated output. Do not edit.\n')
        shutil.copyfile(DIST / 'catalog.json', dest / 'catalog.json')
        shutil.copyfile(SOURCE/'site.css',dest/'site.css')
        (dest/'photos').mkdir()
        for name in PHOTO_FILES:
            shutil.copyfile(photos/name,dest/'photos'/name)
        (dest/'fonts').mkdir()
        for name in FONT_FILES:
            shutil.copyfile(ROOT/name,dest/'fonts'/name)
        for f in ('prep.css','prep.js','brief.js'):
            shutil.copyfile(SOURCE / f, dest / f)
        for path,(html,_) in self.pages.items():
            p = dest / (path.lstrip('/') + 'index.html' if path.endswith('/') else path.lstrip('/'))
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(html, encoding='utf-8')
        allow = [self.origin + p for p,(_,s) in self.pages.items() if s]
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{xml_escape(u)}</loc></url>\n' for u in sorted(allow)) + '</urlset>\n'
        (dest / 'sitemap.xml').write_text(xml)
        (dest / 'robots.txt').write_text('User-agent: Claude-User\nAllow: /\n\nUser-agent: *\nDisallow: /\n')
        safety = '  X-Robots-Tag: noindex, nofollow, noarchive\n  Cache-Control: private, no-store\n'
        (dest / '_headers').write_text('/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n  Permissions-Policy: microphone=(), camera=(), geolocation=()\n'+safety)
        (dest / '_redirects').write_text('# Preserve v2 directory profiles without generating thousands of thin pages.\n/hospitals/:id /hospital-profile/ 200\n/interview-tomorrow /get-ready/ 302\n/interview-tomorrow/ /get-ready/ 302\n')
        (dest / 'employers.json').write_text(json.dumps({k:employer_url(v) for k,v in EMPLOYERS.items()}))
        (dest / 'questions.json').write_text(json.dumps([{'slug':r['slug'],'name':r['name'],'prompts':[{'topic':a,'question':b,'tip':c} for a,b,c in ROLES[r['slug']]['drills']]+r['prompts']} for r in CATALOG['roles']],ensure_ascii=False))
        (dest / 'brief-data.json').write_text(json.dumps({'roles':{r['slug']:{'name':r['name'],'brief':BRIEF_ROLES[r['slug']],'guide':ROLES[r['slug']]} for r in CATALOG['roles']},'employers':{k:{**v,'url':employer_url(v),'checked':CHECKED} for k,v in EMPLOYERS.items()}},ensure_ascii=False))
        print(f'{len(self.pages)} HTML pages, {len(allow)} eligible sitemap URLs. Review output is noindex.')


def make_site(origin):
    s = Site(origin)
    s.add('/', 'Nursing interview questions and practice', 'Get ready for a nursing job interview. Find questions for the job you want, practice what to say and save your notes.', '',
      '<div class="homeframe"><section class="hero photo-hero"><figure class="hero-photo">'+photograph('hero-nurse',hero=True)+'</figure><div class="wrap"><div class="hero-panel"><h1>Get ready for your nursing interview</h1><p>Find questions for the nursing job you want. Think of examples from your own experience, practice out loud, and save your notes to review.</p>'+actions(action('/get-ready/','Start practicing'),action('/roles/','Browse interview questions',True))+'</div></div></section>'
      '<section class="quick"><div class="wrap"><h2>How we can help</h2><div class="quick-grid"><a href="/roles/"><span>01</span><span>Find interview questions</span><span aria-hidden="true">›</span></a><a href="/story-bank/"><span>02</span><span>Think of examples to share</span><span aria-hidden="true">›</span></a><a href="/mock-interview/"><span>03</span><span>Try a mock interview</span><span aria-hidden="true">›</span></a></div></div></section></div>'
      +section('<div class="kicker">Try a question now</div><h2>Tell me about a time you worked through a disagreement.</h2><p>Pick one real moment from a shift, clinical rotation, school project or another job. Say what happened and what you personally did.</p><div class="prompts">'+detail('Try it out loud','What should I include in my answer?','Keep the setup short. Explain what you did, not just what the team did. End with what changed or what you learned.')+'</div>'+action('/get-ready/','Get more questions'))
      +section('<div class="kicker">Where to start</div><h2>What kind of interview are you preparing for?</h2>'+grid([card('/new-grad-rn-interview/','Your first RN interview','Use your clinical rotations, school projects or other jobs to answer questions.'),card('/switches/','A new nursing specialty','Show how your experience applies to a different unit.'),card('/hospitals/','An interview at a specific hospital','See what six hospitals tell new-grad RNs about their residency programs.')]),False)
      +section('<h2>Know what you are practicing</h2><p>We write the practice questions. Hospitals do not give them to us. When an employer publishes its interview process or residency details, we link to that separately.</p>'+link('/sources/','See our sources and coverage')+' · '+link('/about/','About this site')))
    s.add('/roles/', 'Nursing interview questions by role', 'Choose from 11 nursing roles for interview questions, personalized practice themes and questions to ask the hiring team.', 'roles', intro('Interview questions','Find questions for the nursing job you want','Choose a job to see practice questions and tips on what to say. These are not questions supplied by employers.',photo='nursing-roles')+section(grid([card(role_url(r),r['name'],ROLES[r['slug']]['hook'],'Role guide') for r in CATALOG['roles']]),False))
    for r in CATALOG['roles']:
        c = ROLES[r['slug']]; name = r['name']; role_title = name + ' interview questions'; path = role_url(r)
        crumbs = (('/roles/','Nursing roles'),)
        switch = [card('/switches/'+k+'/',v['title'],v['detail']) for k,v in SWITCHES.items() if v['target']==r['slug']]
        extra = '<h2>Coming from another unit?</h2>'+grid(switch) if switch else ''
        if r['slug']=='registered-nurse':
            extra += '<h2>First RN interview?</h2><p>Use your rotations or other jobs to find examples that show what you did and how you learned.</p>'+action('/new-grad-rn-interview/','New grad RN prep',True)
        legacy = [detail(q['topic'],q['question'],q['tip']) for q in r['prompts']]
        tailored = [detail(a,b,d) for a,b,d in c['drills']]
        s.add(path,role_title,c['hook'],'roles',intro('Role guide · Original practice',role_title,c['hook'],crumbs)+section(
            '<h2>What to show in your answers</h2><p>'+e(c['look'])+'</p>'+
            '<h2>Practice questions</h2><p>Answer aloud before opening the tip. Examples should be true and de-identified.</p><div class="prompts">'+''.join(tailored+legacy)+'</div>'+
            hint('Common trap',c['pitfall'])+hint('Ask the interviewer',c['ask'])+
            '<h2>Make this a rehearsal</h2>'+actions(action('/get-ready/?role='+r['slug'],'Practice for this job'),action('/story-bank/','Save examples from my experience',True),action('/practice/?role='+r['slug'],'Filter the question bank',True))+extra),crumbs=crumbs,article=True)
    s.add('/switches/','Nursing specialty switch interview guides','Translate experience into credible interview answers for an ICU, ED, OR or labor and delivery move.','roles',intro('Experienced nurses','Switch nursing specialties','Show what you already know and be honest about what you still need to learn.',photo='nursing-roles')+section(grid([card('/switches/'+k+'/',v['title'],v['detail']) for k,v in SWITCHES.items()]),False))
    for k,v in SWITCHES.items():
        crumbs=(('/switches/','Switch specialties'),)
        prompts=''.join(f'<li><strong>{e(a)}</strong><p>{e(b)}</p></li>' for a,b in v['evidence'])
        s.add('/switches/'+k+'/',v['title'],v['detail'],'roles',intro('Specialty switch · Original coaching',v['title'],v['detail'],crumbs)+section(
            f'<h2>Build your transfer story</h2><p>Use this structure: why {e(v["to"])}; one example from {e(v["from"])} that transfers; one gap you own; and how you want to learn. Check the role posting, then ask whether orientation is designed for nurses new to this specialty.</p><h2>Three examples to prepare</h2><ol class="steps">{prompts}</ol>'+
            hint('Avoid this mistake',v['trap'])+hint('Ask about orientation',v['question'])+
            actions(action('/roles/'+v['target']+'/','Practice target-role questions'),action('/story-bank/','Draft a transfer story',True))),crumbs=crumbs,article=True)
    s.add('/new-grad-rn-interview/','New grad RN interview questions and prep','Use rotations, school work and other jobs to prepare for a new graduate RN or residency interview.','roles',intro('New graduate RN','New grad RN interview questions and prep','You do not need years of bedside employment to show what you did, how you worked with a team and what you learned.')+section(
        '<h2>Find examples before memorizing answers</h2>'+list_of(['From clinicals: one moment you asked for clarification and one time you changed your approach after feedback.','From simulation or a group project: a clear account of your part, including what others did.','From a non-healthcare job: a real example of handling conflict, earning trust or keeping someone informed.'])+
        '<h2>Rehearse both kinds of question</h2><div class="prompts">'+detail('Behavioral','Tell me about a time you found a gap in how the team was communicating.','Tell the short story, then say what you personally did and what changed.')+detail('Hypothetical','Two people ask for help and you lack a key detail. How would you explain your approach?','Say what you need to know and who you would involve, without guessing a treatment or a policy.')+detail('Motivation','Why this unit, and what would you want to learn first?','Name something verifiable about the unit and link it to a real experience or learning goal.')+'</div>'+hint('Ask the interviewer','How does a preceptor give feedback, and what happens if a new nurse needs more supervised time?')+
        actions(action('/get-ready/?stage=new&role=registered-nurse','Practice for a new grad interview'),action('/hospitals/','Explore employer guidance',True))+'<p class="meta">Career guidance: '+link(AMERICAN_NURSE,'American Nurse analysis of new-grad questions')+' and '+link(ANA,'ANA interview tips')+'.</p>'),article=True)
    write_hospitals(s)
    write_tools(s)
    s.add('/sources/','Sources, coverage and tool privacy','Learn how the directory, employer pages, role questions and private browser tools are put together.','',intro('Transparency','Sources, coverage and tool privacy','Use original coaching to rehearse. Verify requirements and hiring steps with the employer.')+section(
        '<h2>Hospital directory</h2><p>'+e(f'{len(CATALOG["facilities"]):,}')+' records come from '+link(CMS,'CMS Hospital General Information')+'. The directory covers U.S. hospitals. It is a dated registry snapshot, not active openings or proof a specific unit hires. Only separately sourced employer guides cover an employer’s published process. Employer pages label original questions separately.</p>'+
        '<h2>Practice content</h2><p>Original, non-clinical prompts and coaching. Our themes were informed by '+link(ANA,'American Nurses Association guidance')+' and '+link(AMERICAN_NURSE,'American Nurse’s analysis of nursing interview questions')+'. We do not offer patient-care instructions or publish unsourced reports as employer questions.</p>'+
        '<h2>Tool privacy</h2><p>Saved examples and notes stay in this browser and are not sent to us. Do not enter names, medical record numbers, dates of care or other identifying information. The mock interview uses a timer only; it does not turn on your microphone or record audio.</p>'+photo_credits()))
    s.add('/about/','About Nursing Interview Prep','Learn how the nursing interview material was prepared and what the preview covers.','',intro('About this preview','About Nursing Interview Prep','Independent interview practice for nurses at different stages of their career.')+section('<h2>How the content was made</h2><p>The practice questions are written for coaching. Employer pages separate official sources from original practice prompts. This project is not affiliated with any employer or licensing body.</p><h2>Review status</h2><p>This material is not presented as clinically reviewed. We do not publish clinical answer keys or claim that an employer asks a question unless the employer documents it.</p><p>'+link('/sources/','Read the sourcing and privacy policy')+'.</p>'))
    s.add('/404.html','Page not found','This nursing interview prep page is unavailable.','',intro('Not found','That page is not here','Start with a role or return to the homepage.')+section(actions(action('/','Return home'),action('/roles/','Browse nursing roles',True))),searchable=False)
    return s


def write_hospitals(s):
    s.add('/hospitals/','Six sourced RN residency guides and hospital registry','Read six sourced new-grad RN employer guides. Use the separate CMS hospital registry for location details only.','hospitals',
        intro('Employer guides · Six programs','RN interview prep by hospital','Six new-grad RN guides cite official employer sources. The hospital directory below is for finding a hospital, not for interview questions.',photo='hospital-team')+section(
        grid([card(employer_url(x),x['name'],x['region'],'Sourced new-grad RN guide') for x in EMPLOYERS.values()])+
        '<hr class="divider"><div class="kicker">Directory only · 5,435 CMS records</div><h2 id="registry">Find a hospital in the registry</h2><p class="meta">This lookup shows a location and facility type, not interview questions, open jobs, or coverage. The registry downloads after you start searching.</p><form class="filters directory-filters" id="hospital-filter" role="search"><label>Hospital or city<input id="query" type="search" placeholder="e.g. Mayo or Sacramento"></label><label>State or territory<select id="state"><option value="">All</option></select></label><button type="submit" class="btn">Search registry</button></form><div id="results"><p>Enter a hospital or city to look it up.</p></div>',False),app='directory')
    s.add('/hospital-profile/','Hospital registry profile','View an individual CMS directory entry and choose a nursing interview prep resource.','hospitals',intro('CMS registry','Hospital registry profile','The directory record is not an employer hiring guide.',(('/hospitals/','Hospital directory'),))+section('<div id="profile"><p>Enable JavaScript to see this record.</p></div>'),searchable=False,app='profile')
    for x in EMPLOYERS.values():
        title = x['name'] + ' new grad RN interview prep'
        desc = f'Prepare for the {x["name"]} RN residency interview with official program details and original practice. {x["region"]}.'
        crumbs=(('/hospitals/','Hospital directory'),)
        s.add(employer_url(x),title,desc,'hospitals',intro('Hospital guide · New grad RN',title,x['region']+'. Official program information and original coaching are kept separate.',crumbs)+section(
            '<div class="label-row"><span class="badge">Employer-published</span><span class="meta">Source checked '+CHECKED+'</span></div><h2>What the employer says</h2>'+list_of(x['facts'])+'<p>'+link(x['source'],x['label'])+'. Check the current posting for eligibility, unit availability and dates.</p><hr class="divider">'+
            '<div class="label-row"><span class="badge neutral">Original practice</span></div><h2>How to prepare</h2><p>'+e(x['angle'])+'</p><p class="meta">We have not verified that this employer asks the practice question below.</p><div class="prompts">'+detail('Original prompt',x['prompt'],'Give a concise example, your own actions and the outcome. Keep it non-identifying.')+'</div>'+hint('Ask the interviewer',x['ask'])+
            actions(action('/new-grad-rn-interview/','New grad RN guide'),action('/get-ready/?role=registered-nurse&stage=new&employer='+next(k for k,v in EMPLOYERS.items() if v is x),'Practice for this program',True))),crumbs=crumbs,article=True)


def write_tools(s):
    s.add('/tools/','Nursing interview practice tools','Get nursing interview questions, save examples from your experience and practice out loud with a timer.','tools',intro('Free practice tools','Practice for your nursing interview','Start with questions for your job, or go straight to the part you want to work on.',photo='practice-notes')+section(grid([
        card('/get-ready/','Get questions for your interview','Tell us what job you want. We’ll give you five questions to practice.'),card('/story-bank/','Save examples from your experience','Think of real experiences you can talk about when they ask for an example.'),card('/mock-interview/','Try a mock interview','Answer five questions out loud with a timer. We don’t record you.'),card('/practice/','Browse practice questions','Find questions by nursing job or topic.')]),False))
    roles_order=sorted(CATALOG['roles'],key=lambda r:(r['slug']!='registered-nurse',r['name']))
    role_options=''.join(f'<option value="{e(r["slug"])}">{e(r["name"])}</option>' for r in roles_order)
    stage_options='<option value="new">New grad or new to this job</option><option value="experienced">I’ve done this job before</option><option value="switch">I’m switching specialties</option>'
    employers='<option value="">No program selected</option>'+''.join(f'<option value="{e(k)}">{e(v["name"])}</option>' for k,v in sorted(EMPLOYERS.items(),key=lambda r:r[1]['name']))
    s.add('/get-ready/','Practice for your nursing job interview','Get five questions for your nursing interview, add examples from your experience, practice out loud, and print or copy your notes.','tools',intro('Start here','Practice for your nursing interview','Tell us which job you’re applying for. We’ll give you five questions and help you think about what to say.')+section(
      '<div class="brief-steps" aria-label="How to practice"><span>1. Get questions</span><span>2. Add your examples</span><span>3. Practice out loud</span></div><form id="brief-form" class="tool-panel"><div class="filters"><label>What job are you applying for?<select id="brief-role" required>'+role_options+'</select></label><label>Where are you in your career?<select id="brief-stage">'+stage_options+'</select></label></div><details id="brief-employer-area" class="brief-program"><summary>Add a hospital program (optional)</summary><div class="filters"><label>New-grad RN program<select id="brief-employer">'+employers+'</select></label></div><p class="meta" id="brief-coverage">See information from the employer if your new-grad RN program is on this list.</p></details><button class="btn" id="brief-build" type="submit" disabled>Show me my questions</button></form><p class="meta" id="brief-status" role="status"></p><div id="brief-result" class="tool-output" hidden></div><noscript>Enable JavaScript to get questions for your interview, or <a href="/roles/">browse the role guides</a>.</noscript>'),app='brief')
    s.add('/story-bank/','Examples for nursing interview answers','Save examples from your own experience to use when answering nursing interview questions. Your notes stay in your browser.','tools',intro('Prepare your answers','Save examples from your experience','When they ask “Tell me about a time,” have a real example ready. Write down what happened, what you did, and what changed.')+section(
        '<p><a class="return-to-brief" href="/get-ready/?resume=1">Back to my practice questions</a></p><p class="hint privacy">Saved to this browser only. Do not enter patient or coworker names, dates of care or other identifying details. Nothing is uploaded.</p><form class="tool-panel" id="story-form"><input type="hidden" id="story-id"><div class="filters"><label>Give it a name<input id="story-label" required maxlength="80" placeholder="e.g. A clearer shift handoff"></label><label>Skill<select id="story-topic"><option>Teamwork</option><option>Feedback</option><option>Conflict</option><option>Speaking up</option><option>Patient communication</option><option>Prioritization</option><option>Learning a skill</option></select></label></div><label>What happened?<textarea id="story-context" required maxlength="1200" rows="3" placeholder="What was happening? What was your part?"></textarea></label><label>What did you do?<textarea id="story-action" required maxlength="1200" rows="3" placeholder="What did you personally do?"></textarea></label><label>What changed or what did you learn?<textarea id="story-result" required maxlength="1200" rows="3" placeholder="What changed or what would you do differently?"></textarea></label><div class="actions"><button class="btn" id="story-save">Save example</button><button class="btn btn-outline" id="story-cancel" type="button" hidden>Cancel edit</button></div></form><p role="status" id="story-status" class="meta"></p><h2>My examples</h2><div id="story-list" aria-label="Saved examples"><p>Enable JavaScript to use this local tool.</p></div><button id="story-clear" type="button" class="btn btn-outline" hidden>Clear all examples on this device</button>'+hint('Need a starting point?','Revisit one clinical rotation, shift, simulation or other job. Write the honest, non-identifying version, then practice it in your own words.')),app='story')
    s.add('/mock-interview/','Timed nursing mock interview','Practice five original nursing interview prompts out loud with a private timer and a short reflection.','tools',intro('Spoken practice · No recording','Try a timed nursing mock interview','Say your answers out loud. Follow the timer, then note what you would improve. No mic, recording or automatic grading.')+section(
        '<p id="mock-from-brief" class="hint" hidden></p><form class="tool-panel" id="mock-form"><div class="filters"><label>Practice role<select id="mock-role">'+role_options+'</select></label><label>Time per question<select id="mock-seconds"><option value="60">60 seconds</option><option value="90" selected>90 seconds</option><option value="0">Untimed</option></select></label></div><button class="btn" id="mock-start" disabled>Start five-question mock</button></form><section id="mock-live" class="tool-panel" hidden aria-label="Current mock question"><div class="label-row"><p id="mock-progress" class="badge"></p><p id="mock-clock" class="timer" aria-label="Time remaining"></p></div><h2 id="mock-question" tabindex="-1"></h2><p role="status" id="mock-status" class="meta"></p><details id="mock-tip"><summary>Reveal the coaching tip</summary><p id="mock-tip-copy"></p></details><div class="actions"><button type="button" class="btn" id="mock-next">Next question</button><button type="button" class="btn btn-outline" id="mock-pause">Pause timer</button><button type="button" class="btn btn-outline" id="mock-repeat">Restart this timer</button><button type="button" class="btn btn-outline" id="mock-stop">End mock</button></div></section><section id="mock-done" hidden class="tool-output" tabindex="-1"><h2>Make the next answer stronger</h2><p id="mock-recap"></p>'+list_of(['Which question took longest to start?','Did you say what you personally did and what changed?','What is one follow-up question you would ask the employer?'])+'<div id="mock-brief-return" hidden><form id="mock-reflection" class="tool-panel"><label>What would you say differently next time?<textarea id="mock-note" rows="3" maxlength="350" placeholder="e.g. Say what I did before explaining what the team did."></textarea></label><button class="btn">Save this to my notes</button></form><p role="status" id="mock-save-status" class="meta"></p>'+actions(action('/get-ready/?resume=1#brief-export','Back to my questions and notes',True))+'</div></section>'),app='mock')
    all_options=role_options
    s.add('/practice/','Nursing practice question bank','Explore original nursing interview practice prompts by role or question topic, with concise answer coaching.','tools',intro('Original practice','Practice one question at a time','Use filters to find a prompt, answer aloud first, then open the coaching tip.')+section('<div class="filters"><label>Nursing role<select id="practice-role"><option value="">All roles</option>'+all_options+'</select></label><label>Topic<select id="practice-topic"><option value="">All topics</option></select></label></div><div id="practice-out"><p>Enable JavaScript to filter questions, or '+link('/roles/','browse the static role guides')+'.</p></div>'),app='practice')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT / 'build')
    parser.add_argument('--origin',default='http://127.0.0.1:8000')
    parser.add_argument('--photo-dir',type=Path,help='Use an existing folder of optimized preview photos instead of downloading them.')
    a = parser.parse_args()
    u = urlparse(a.origin)
    if u.scheme not in ('http','https') or not u.hostname or u.path not in ('','/') or u.query or u.fragment or u.username or u.password:
        parser.error('--origin must be a base URL only')
    CATALOG = disk_json(DIST / 'catalog.json')
    ROLES = disk_json(SOURCE / 'roles.json')
    EMPLOYERS = disk_json(SOURCE / 'employers.json')
    SWITCHES = disk_json(SOURCE / 'switches.json')
    BRIEF_ROLES = disk_json(SOURCE / 'brief_roles.json')
    PHOTOS = disk_json(SOURCE / 'credits.json')
    PHOTO_FILES = tuple(k+'.webp' for k in PHOTOS) + ('hero-nurse-small.webp',)
    assert set(BRIEF_ROLES) == set(ROLES), 'Every role needs a tailored brief.'
    assert {x['slug'] for x in CATALOG['roles']} == set(ROLES), 'Every role needs a guide.'
    assert set(EMPLOYERS) <= {x['id'] for x in CATALOG['facilities']}, 'Curated guides need verified registry IDs.'
    with TemporaryDirectory() as tmp:
        photos = a.photo_dir or Path(tmp)
        if not a.photo_dir:
            for name in PHOTO_FILES:
                request = Request(PHOTO_ORIGIN+'/photos/'+name, headers={'User-Agent':'Mozilla/5.0 (compatible; NursingInterviewPrepReview/1.0)'})
                with urlopen(request, timeout=15) as asset:
                    raw = asset.read(1_000_000)
                if raw[:4] != b'RIFF' or raw[8:12] != b'WEBP':
                    raise ValueError('Expected WebP: '+name)
                (photos/name).write_bytes(raw)
        make_site(a.origin.rstrip('/')).output(a.output.resolve(),photos)
