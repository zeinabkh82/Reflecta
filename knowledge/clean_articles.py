"""Reflecta Companion: web_v3 -> review candidates. Standard library only."""
import re, json, html, hashlib, os
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'review' / 'web_v3'
OUT = ROOT / 'processed' / 'clean_v1'

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def write(p, data):
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(data if isinstance(data,str) else json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(tmp,p)

def key(s):
    return ' '.join(s.replace('‌',' ').replace('ك','ک').replace('ي','ی').split())

def clean(d):
    host=urlsplit(d['url']).hostname or ''
    lines=[x.strip() for x in re.split(r'\n\s*\n',d['text']) if x.strip()]
    kept=[]; log=[]; stop=''; card=False
    def audit(i,x,reason):
        log.append(dict(block=i,reason=reason,text=x))
    for i,x in enumerate(lines,1):
        s=key(x)
        if not stop:
            if host=='mag.30book.com' and s.startswith('معرفی کتاب') and 'قیمت:' in lines[i:]:
                stop='فهرست فروش کتاب و انتهای صفحه'
            elif host=='razavibrain.com' and s.startswith('واحد تحقیق و توسعه:'):
                stop='فهرست خدمات کلینیک'
            elif host=='esanj.ir' and s.startswith('اصطلاحات مهم این مقاله'):
                stop='ابزار سایت و پرسش‌های بدون پاسخ'
            elif i>len(lines)*.6 and re.match('این مقاله چقدر برای شما|آیا این مقاله برای شما|میانگین امتیاز|تعداد آرا ثبت شده',s):
                stop='امتیازدهی و مطالب پیشنهادی'
        if stop:
            audit(i,x,stop);continue
        if host=='snapp.doctor' and s.startswith('روانشناسان اسنپ دکتر'):
            card=True
        if card:
            if re.match('روانشناسان اسنپ دکتر|روانشناس خانواده$|پژوهشگر دکتری تخصصی|روانشناس و مشاور$',s):
                audit(i,x,'کارت معرفی متخصص');continue
            card=False
        if (s==key(d['title']) or re.match(r'^(?:ساعت کاری$|شنبه الی چهارشنبه|به روزرسانی شده در|\d+ دقیقه مطالعه$|تعداد بازدید|عنوان مطالب \(|برچسب ها|دسته بندی:|نویسنده:|دانستنی های روان رشد|این مقاله توسط .*نظر تخصصی|منابع\s*[:：]|به نقل از (?:وب )?سایت|آنچه پس از خواندن این مقاله)',s)):
            audit(i,x,'فراداده، عنوان یا ارجاع');continue
        if re.match('بیشتر بدانید[: ]|تالارهای گفت|مشاوره پزشکی با بهترین|مشاوران روان رشد|در روان رشد امکان|برای کسانی که به دنبال خدمات حرفه|می تونید به جهت کسب اطلاعات|اگر در این زمینه یا حوزه های دیگر|در همین راستا پیشنهاد|حالا که صحبت از کمک گرفتن|توضیحات بیشتر در این خصوص را در بخش خلاصه',s):
            audit(i,x,'دعوت به اقدام یا ارجاع');continue
        if host.endswith('darmankade.com') and re.match('در ادامه بهترین برنامه و اپلیکیشن|اپلیکیشن [a-zA-Z]',s):
            audit(i,x,'معرفی اپلیکیشن');continue
        parts=re.split(r'(?<=[.!؟])\s+',x)
        good=[]
        for a in parts:
            if re.search('مشاوره روانشناسی آنلاین|این کتاب به شما کمک می کند که عصبانیت|درمانکده|اسنپ دکتر|روان رشد را مطالعه|کلینیک تخصصی مهر رضوی|بوکاپو|دکترساینا|درباره ی این مطلب دارید|ای سنج همراه|اپلیکیشن .*نصب|کلیک کنید|ثبت نام کنید|رزرو نوبت',key(a)):
                audit(i,a,'نام تجاری یا دعوت به اقدام')
            else: good.append(a)
        x=' '.join(good)
        if x: kept.append((i,x))
    while kept and kept[-1][1].endswith('؟') and len(kept[-1][1])<120:
        i,x=kept.pop();audit(i,x,'پرسش پایانی بدون پاسخ')
    while kept and key(kept[-1][1]) in ('سوالات متداول','سؤالات متداول'):
        i,x=kept.pop();audit(i,x,'عنوان خالی')
    text='\n\n'.join(x for _,x in kept)
    flags=list(d.get('flags',[]))
    patterns={'clinical':'دارو|قرص|تجویز|دمنوش|مکمل|دوز مصرف','sensitive':'خودکشی|خودآزاری|آسیب به خود|خودزنی','marketing':'رزرو|تبلیغ|کد تخفیف|نوبت بگیر|اپلیکیشن|مشاوره آنلاین|تومان|www\\.|https?://','context':'جنگ|گزارش'}
    hits={k:[i for i,x in kept if re.search(v,key(x))] for k,v in patterns.items()}
    flags.extend(k for k,v in hits.items() if v)
    if len(text)<len(d['text'])*.75: flags.append('large change')
    if len(kept)!=len(set(x for _,x in kept)):flags.append('duplicate blocks')
    if text and text[-1] in '،:؛':flags.append('possible truncation')
    result={k:d.get(k) for k in ('id','title','url','final_url','published_raw','extracted_at','language','direction')}
    result.update(text=text,source_blocks=[i for i,_ in kept],flags=flags,review_blocks=hits,
                  reviewed=False,ready_for_index=False,source_sha256=hashlib.sha256(d['text'].encode()).hexdigest())
    return result,log

def main():
    report=read(SRC/'report.json')
    OUT.mkdir(exist_ok=True,parents=True)
    records=[]; changes={}; view=[]; esc=html.escape
    for url,r in report.items():
        name=r['id']
        if not re.fullmatch('FA-[0-9a-f]{12}',name):raise ValueError(name)
        rec=dict(id=name,url=url,status='FAILED',reason=r.get('error',''))
        records.append(rec)
        if r['status']=='FAILED':continue
        try:
            d=read(SRC/(name+'.json'))
            if d['id']!=name or d['url']!=url or len(d['text'])!=r['characters']:
                raise ValueError('report mismatch')
            rec.update(title=d['title'],before=len(d['text']),status='HOLD')
            if len(d['text'])<500:
                rec['reason']='short source';continue
            out,log=clean(d)
        except (ValueError,KeyError,OSError,TypeError) as err:
            rec.update(status='HOLD',reason=str(err));continue
        changes[name]=log
        rec.update(after=len(out['text']),flags=out['flags'],changes=len(log))
        if rec['after']<500:
            rec['reason']='short after cleaning';continue
        rec.update(status='REVIEW',file=name+'.json')
        write(OUT/rec['file'],out)
        view.append('<details><summary>'+esc(out['title'])+' · '+str(len(log))+' تغییر</summary><small dir="ltr">'+name+' | '+esc(', '.join(out['flags']))+'</small>')
        view.append('<details><summary>موارد جداشده</summary>'+''.join(f"<p>{a['block']} · {esc(a['reason'])} — {esc(a['text'])}</p>" for a in log)+'</details>')
        view.extend(f'<p><small>{i}</small> {esc(x)}</p>' for i,x in zip(out['source_blocks'],out['text'].split('\n\n')))
        view.append('</details>')
    counts=dict(Counter(x['status'] for x in records))
    write(OUT/'manifest.json',dict(counts=counts,records=records))
    write(OUT/'changes.json',changes)
    write(OUT/'review.html','<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><title>بازبینی همراه من</title><style>body{font:17px/2 Tahoma,sans-serif;max-width:900px;margin:auto;padding:2em;color:#302945}details{padding:.6em;border-bottom:1px solid #ddd}summary{cursor:pointer;color:#543995}small{color:#946134}details details{background:#fff6e6}</style><h1>همراه من | پیش‌نویس برای بازبینی</h1><p>شماره کنار متن به بند فایل نسخه سوم اشاره دارد. هیچ مقاله‌ای برای ورود به پایگاه دانش تأیید نشده است.</p>'+''.join(view)+'</html>')
    print(counts, 'READY:',0)
    print(OUT/'review.html')

if __name__=='__main__': main()
