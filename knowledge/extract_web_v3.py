"""Reflecta • Persian web article review. Run from knowledge/extract_web.py."""
import argparse, hashlib, html, json, re, time, unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
OUT = BASE / "review" / "web_v3"
JS = r"""() => {
 const skip = 'aside,nav,footer,form,figure,figcaption,svg,video,audio,iframe,picture,img,canvas,script,style,noscript,button,dialog,[hidden],[aria-hidden=true],[role=navigation],[role=banner],[role=complementary],[role=dialog],[data-ad-slot],[data-ad-client],ins.adsbygoogle';
 const ad = /(?:^|[\s_-])(?:ads?\d*|advert\w*|banner\w*|promo\w*|sponsor\w*|yektanet\w*|tapsell\w*|sidebar\w*|side-bar|related\w*|recommended\w*|comments?\w*|replies|comment-list|reviews-list|newsletter|breadcrumb\w*|share|social-share|popup|widget-area|outbrain|taboola|toc|cta|author-box)(?:$|[\s_-])/i;
 const pitch = /تبلیغات|رپورتاژ|اسپانسر|نوبت بگیر|رزرو نوبت|دریافت نوبت|مشاوره آنلاین|کد تخفیف|خرید کنید|کلیک کنید|همین حالا ثبت|بیشتر بخوانید|مطالب مرتبط|پیشنهاد ویژه|ثبت سفارش|مشاهده محصول/;
 function bad(e){
   if(e.matches('[itemprop="comment"],[data-comment-id],[data-testid="comment"]')) return true;
   if(e.matches(skip) || ad.test([e.id,e.className,e.getAttribute('data-testid')].join(' '))) return true;
   if(pitch.test(e.getAttribute('aria-label')||'')) return true;
   if(e.matches('a') && (pitch.test(e.textContent)||/sponsored/i.test(e.rel)||/utm_medium=(cpc|affiliate)|[?&](aff_id|affiliate|ad_id)=|yektanet\.|tapsell\.|doubleclick\.|adservice\.|^tel:|^mailto:/i.test(e.href)||e.querySelector('img,picture'))) return true;
   const s=getComputedStyle(e);
   return s.display==='none'||s.visibility==='hidden'||s.opacity==='0'||s.position==='fixed';
 }
 function excluded(e){
   for(let p=e;p && p!==document.body;p=p.parentElement) if(bad(p)) return true;
   return false;
 }
 function read(e){
   if(e.nodeType===3) return e.nodeValue;
   if(e.nodeType!==1||bad(e)) return '';
   if(e.tagName==='BR') return '\n';
   return Array.from(e.childNodes,read).join('');
 }
 const selector='p,h2,h3,h4,h5,li,blockquote,div,section';
 const rows=[], roots=new Map();
 let removed=0;
 for(const el of document.querySelectorAll(selector)){
   if(el.querySelector(selector)||el.closest('a')) continue;
   const r=el.getBoundingClientRect();
   if(r.width<80||r.height<3||r.right<0||r.left>=innerWidth||excluded(el)) continue;
   const before=el.innerText.trim();
   if(!before) continue;
   const text=read(el).trim();
   const links=Array.from(el.querySelectorAll('a')).reduce((n,a)=>n+a.innerText.length,0);
   if(!text||pitch.test(text.replace(/\u200c/g,' '))||links>before.length*.55){removed++;continue;}
   const root=el.closest('[itemprop~=articleBody],.entry-content,.post-content,.article-content,.article-body,.post-body,.single-content')||el.closest('article')||el.closest('main,[role=main]')||document.body;
   if(!roots.has(root)) roots.set(root,roots.size);
   rows.push({text,x:Math.round(r.x),w:Math.round(r.width),y:Math.round(r.y+scrollY),
     root:roots.get(root),tag:root.tagName,heading:el.tagName.startsWith('H'),
     weight:root===document.body?1:root.matches('main,[role=main]')?1.3:root.matches('article')?2:2.6});
 }
 const h=Array.from(document.querySelectorAll('h1')).find(e=>!excluded(e)&&e.offsetWidth);
 return {rows,removed,title:h?read(h):document.title,width:innerWidth};
}"""

def clean(s):
    s = unicodedata.normalize("NFC", s).translate(str.maketrans("يك", "یک", "ـ"))
    s = re.sub(r'[\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]', '', s)
    s = re.sub(r'https?://\S+|www\.\S+', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r' +([،؛؟!…»)])', r'\1', s)
    s = re.sub(r'([«(]) +', r'\1', s)
    return re.sub(r'([،؛؟])(?=[آ-ی])', r'\1 ', s)

def select(data):
    groups = []
    for row in data['rows']:
        text = clean(row['text'])
        if not text or not re.search('[آ-ی]', text):
            continue
        row['text'] = text
        x,w = row['x'], row['w']
        for g in groups:
            a,b = g['x'],g['w']
            overlap = min(x+w,a+b)-max(x,a)
            if g['root']==row['root'] and overlap >= .58*min(w,b) and abs(x+w/2-a-b/2)<.39*max(w,b):
                break
        else:
            g = dict(x=x,w=w,root=row['root'],tag=row['tag'],score=0,lines=[])
            groups.append(g)
        if g['lines'] and text == g['lines'][-1]:
            continue
        g['lines'].append(text)
        if not row['heading'] and len(text)>=35:
            g['score'] += min(len(text),700)*row['weight']*min(1,w/500)
    groups.sort(key=lambda g:g['score'],reverse=True)
    if not groups or not groups[0]['score']:
        raise ValueError('No readable article column')
    best = groups[0]
    text = '\n\n'.join(best['lines'])
    flags=[]
    if len(groups)>1 and groups[1]['score'] >= .65*best['score']:
        flags.append('ambiguous columns')
    if best['tag']=='BODY':
        flags.append('no article container')
    if len(text)<500 or len(re.findall('[آ-ی]',text))<200 or '�' in text or not data['title'].strip():
        flags.append('check length, title or encoding')
    return dict(title=clean(data['title']),text=text,flags=flags,
                columns=[{k:v for k,v in g.items() if k!='lines'} for g in groups[:5]],
                viewport=data['width'],filtered_blocks=data['removed'])

def save(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(path)

def preview(doc):
    esc=html.escape
    title=esc(doc['title'])
    paragraphs=''.join('<p>'+esc(t)+'</p>' for t in doc['text'].split('\n\n'))
    return f"""<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{title}</title><style>body{{max-width:760px;margin:3em auto;padding:1em;
    font:18px/2 Tahoma,sans-serif;color:#292440;overflow-wrap:anywhere;text-align:right}}
    h1{{font-size:1.4em}}small{{color:#735198}}</style>
    <small>پیش‌نویس برای بازبینی · {esc(urlsplit(doc['url']).hostname or '')}</small>
    <h1>{title}</h1>{paragraphs}</html>"""

def editorial(doc):
    """Review candidates only. Preserve the source in web_v2."""
    lines = doc['text'].split('\n\n')
    omit, edits, kept = [], [], []
    host = urlsplit(doc['url']).hostname or ''
    impo = host in ('impo.app','www.impo.app')
    # A reply greeting alone is weak evidence. Require a closing section as well.
    end = len(lines)
    closed = False
    for i, t in enumerate(lines):
        if t in ('کلام پایانی','سخن پایانی','جمع‌بندی','نتیجه‌گیری'):
            closed = True
        if t.rstrip(':') in ('دیدگاه کاربران','نظرات کاربران','ثبت دیدگاه','ارسال نظر','دیدگاه‌ها'):
            end = i
            break
        if impo and re.match(r'^ایمپویی جان[، ]+سلام', t):
            if closed and i > 0 and i >= len(lines)*.7:
                end = i-1
                doc['flags'].append('verify inferred comment boundary')
                break
            doc['flags'].append('possible user comments')
    for i, t in enumerate(lines):
        reason = None
        if i >= end:
            reason = 'possible comments'
        elif t.startswith('تاریخ انتشار:'):
            doc['published_raw']=t.partition(':')[2].strip()
            reason = 'metadata'
        elif re.search(r'^(?:ویدئو:|ویدیو:|برای ثبت این جلسه|شما این جلسه از|مطالب پیشنهادی|مقالات مرتبط|تبلیغات$)',t):
            reason = 'navigation'
        elif impo and (t.startswith(('با ثبت نشانه‌های روزانه','توصیه‌هایی متناسب با حال','سلامت جسمت به روانت','وقتشه ایمپو','ایمپو به‌عنوان اپلیکیشنی')) or 'در این قسمت از اپلیکیشن ایمپو' in t or 'در ادامه این مقاله از ایمپو' in t):
            reason = 'promotion'
        elif re.search(r'(?:اپلیکیشن|برنامه|ایمپو).{0,30}نصب کن|پلتفرم ایمپو|نظرات خود را با ما|برای خرید کلیک', t):
            sentences = re.split(r'(?<=[.!؟])\s+',t)
            idx = next((j for j,s in enumerate(sentences) if re.search(r'نصب کن|پلتفرم ایمپو|نظرات خود را با ما|برای خرید کلیک',s)),0)
            if idx:
                prefix = ' '.join(sentences[:idx])
                if prefix.startswith('در این مطلب پاسخ دادیم'):
                    reason='outro'
                else:
                    t=prefix
                    edits.append(i+1)
            else:
                reason='promotion'
        if reason:
            omit.append({'block':i+1,'reason':reason})
        else:
            kept.append(t)
    doc.update(text='\n\n'.join(kept),removed=omit,trimmed=edits,reviewed=False,ready_for_index=False)
    if len(doc['text'])<500:
        doc['flags'].append('short after filtering')
    if re.search(r'قرص|داروی|داروها|تجویز',doc['text']):
        doc['flags'].append('medical content requires review')
    if 'گزارش' in doc['title']:
        doc['flags'].append('descriptive report: check scope')
    if re.search(r'نظرات کاربران|سلام دکتر|سلام وقت|ثبت نام کنید|کد تخفیف|نصب کنید|رزرو کنید',doc['text']):
        doc['flags'].append('possible comments or advertising')
    return doc

def replay():
    files=sorted((BASE/'review'/'web_v2').glob('FA-*.json'))
    if not files:
        raise SystemExit('No web_v2 drafts found')
    OUT.mkdir(exist_ok=True,parents=True)
    for path in files:
        doc=editorial(json.loads(path.read_text(encoding='utf-8-sig')))
        save(OUT/path.name,doc)
        (OUT/path.with_suffix('.html').name).write_text(preview(doc),encoding='utf-8')
        print(path.stem, 'removed',len(doc['removed']),'trimmed',len(doc['trimmed']),doc['flags'])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--limit',type=int)
    parser.add_argument('--new-only', action='store_true', help='Fetch only previously unseen URLs')
    parser.add_argument('--retry',action='store_true',help='Retry failed URLs only')
    parser.add_argument('--offline',action='store_true')
    args=parser.parse_args()
    if args.offline:
        return replay()
    urls=[u.strip() for u in (BASE/'metadata'/'urls.txt').read_text(encoding='utf-8-sig').splitlines() if u.strip()]
    if not urls or len(set(urls))!=len(urls) or any(not u.startswith('https://') or u.count('https://')!=1 or not urlsplit(u).hostname for u in urls):
        raise SystemExit('Check urls.txt: expected unique HTTPS URLs')
    OUT.mkdir(exist_ok=True,parents=True)
    report=OUT/'report.json'
    records=json.loads(report.read_text(encoding='utf-8')) if report.exists() else {}
    if args.new_only:
        urls = [url for url in urls if url not in records]
        if not urls:
            print("No new URLs")
            return
    else:
        records = {u: records[u] for u in urls if u in records}
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for i,url in enumerate(urls[:args.limit],1):
            key='FA-'+hashlib.sha256(url.encode()).hexdigest()[:12]
            if args.retry and records.get(url,{}).get('status') in ('DRAFT','CHECK'):
                continue
            print(f'[{i}/{len(urls)}] {urlsplit(url).hostname}',flush=True)
            ctx=browser.new_context(viewport={'width':1440,'height':1000},locale='fa-IR',service_workers='block',accept_downloads=False)
            try:
                page=ctx.new_page()
                page.route('**/*',lambda r:r.abort() if r.request.resource_type in ('image','media') or r.request.is_navigation_request() and r.request.frame!=page.main_frame else r.continue_())
                resp=page.goto(url,wait_until='domcontentloaded',timeout=45000)
                if not resp or not resp.ok or 'html' not in resp.headers.get('content-type',''):
                    raise ValueError(f'HTTP {resp.status if resp else "no response"} or non-HTML')
                page.wait_for_timeout(2200)
                data=page.evaluate(JS)
                doc=select(data)
                doc.update(id=key,url=url,final_url=page.url,language='fa',direction='rtl',
                           reviewed=False,ready_for_index=False,extracted_at=datetime.now(timezone.utc).isoformat())
                editorial(doc)
                status='CHECK' if doc['flags'] else 'DRAFT'
                save(OUT/(key+'.json'),doc)
                (OUT/(key+'.html')).write_text(preview(doc),encoding='utf-8')
                records[url]=dict(id=key,status=status,title=doc['title'],flags=doc['flags'],characters=len(doc['text']))
                print(status,key,doc['title'],doc['flags'])
            except Exception as exc:
                records[url]=dict(id=key,status='FAILED',error=str(exc)[:300])
                print('FAILED',str(exc)[:160])
            finally:
                ctx.close()
                save(report,records)
                time.sleep(2)
        browser.close()
    for status in ('DRAFT','CHECK','FAILED'):
        print(status,sum(r['status']==status for r in records.values()))
    print('Report:',report)

if __name__=='__main__':
    main()
