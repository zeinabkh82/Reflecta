"""Generate proposed topic metadata separately from review decisions."""
from pathlib import Path
import json, hashlib, html
from collections import Counter

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'processed'/'clean_v1'
DEST=ROOT/'metadata'
TOPICS={}
for line in """60a865ef94c8 استرس و اضطراب|شناخت استرس
cbfac725c5d5 خواب و سلامت جسم|بی‌خوابی
c7a6d2db84d6 جنگ و ناامنی|گزارش تجربه زنان در جنگ
cea0f5317a94 جنگ و ناامنی|امنیت روانی پس از جنگ
db3be1ecc8fb خلق و هیجان|افسردگی
697aaa57e85d خواب و سلامت جسم|خستگی مزمن
5207089ea47a خلق و هیجان|ذهن‌آگاهی
74493cad2ba7 خلق و هیجان|تحمل پریشانی
9fb14071acb1 استرس و اضطراب|فشار فکری
606076aeef29 کار و عادت‌ها|اهمال‌کاری
5aeb30288554 کار و عادت‌ها|انضباط شخصی
cd12f2786339 روابط|رابطه از راه دور
f50cfafdc520 روابط|رابطه آسیب‌زا
d48a2dbfba17 روابط|گسلایتینگ
f1b9c22d3b6c استرس و اضطراب|اضطراب صبحگاهی
f8df22966362 استرس و اضطراب|اضطراب شبانه
e790edd0cf3c فشار اقتصادی|تورم و گرانی
3bd02bd625f7 فشار اقتصادی|استرس مالی
3dd1a65e4943 کار و عادت‌ها|فرسودگی شغلی
0683f5a8e479 روابط|تروما و روابط عاطفی
ebe119a24009 خواب و سلامت جسم|استرس و علائم گوارشی
44f1809be5ac خلق و هیجان|مدیریت خشم
c25ebe8ed7d4 خودارزیابی|کمال‌گرایی
e810c62660dd خودارزیابی|خودسرزنشی
ec764f9dbff2 خودارزیابی|خودکم‌بینی و مقایسه
73b28e5a0edb استرس و اضطراب|اضطراب اجتماعی
8fee6b86d59e خلق و هیجان|ناامیدی
6db2782df18b استرس و اضطراب|نشخوار فکری
58e8f5c5165b سوگ و فقدان|تجربه سوگ
81a547a45d77 سوگ و فقدان|کنار آمدن با فقدان""".splitlines():
    ident, labels=line.split(' ',1)
    TOPICS['FA-'+ident]=labels.split('|')

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    items=[]
    for row in read(SRC/'manifest.json')['records']:
        if row['status']!='REVIEW': continue
        uid=row['id']
        doc=read(SRC/(uid+'.json'))
        if doc['id']!=uid or doc['url']!=row['url'] or not doc['text'].strip():
            raise ValueError('Check '+uid)
        category,topic=TOPICS.get(uid,['نیاز به دسته‌بندی',''])
        items.append(dict(id=uid,title=doc['title'],url=doc['url'],category=category,
                          topic=topic,flags=doc['flags'],review_blocks=doc['review_blocks'],
                          text_sha256=hashlib.sha256(doc['text'].encode()).hexdigest(),
                          status='pending_review',ready_for_index=False))
    if len(set(d['id'] for d in items))!=len(items): raise ValueError('Duplicate IDs')
    DEST.mkdir(exist_ok=True,parents=True)
    (DEST/'topics.suggested.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
    counts=Counter(x['category'] for x in items)
    esc=html.escape
    page=['<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>همراه من | موضوع‌ها</title><style>body{max-width:850px;margin:auto;padding:1em;font:17px/2 Tahoma,sans-serif;color:#302945}h2{color:#594192}details{border-bottom:1px solid #ccc;padding:.6em}summary{cursor:pointer}small{color:#80653d}mark{background:#ffedb9}</style><h1>موضوع‌های همراه من</h1><p>همه مقاله‌ها در انتظار بازبینی هستند. رنگ زرد فقط نشانه تطبیق واژه است.</p>']
    for cat in sorted(counts,key=lambda c:c!='خودارزیابی'):
        page.append(f'<h2>{esc(cat)} ({counts[cat]})</h2>')
        for item in sorted(items,key=lambda d:d['id']!='FA-ec764f9dbff2'):
            if item['category']!=cat:continue
            doc=read(SRC/(item['id']+'.json'))
            page.append('<details><summary>'+esc(item['topic'] or item['title'])+'</summary><b>'+esc(item['title'])+'</b><p dir="ltr">'+esc(item['id'])+'</p>')
            page.append('<p dir="ltr">'+esc(' | '.join(item['flags']))+'</p>')
            hits={n for nums in item['review_blocks'].values() for n in nums}
            for n,t in zip(doc['source_blocks'],doc['text'].split('\n\n'),strict=True):
                tag='mark' if n in hits else 'span'
                page.append(f'<p><small>{n}</small> <{tag}>{esc(t)}</{tag}></p>')
            page.append('</details>')
    (DEST/'topics.html').write_text(''.join(page)+'</html>',encoding='utf-8')
    print('Articles:',len(items),'Categories:',len(counts),'Unmapped:',counts['نیاز به دسته‌بندی'],'Ready: 0')

if __name__=='__main__':
    main()
