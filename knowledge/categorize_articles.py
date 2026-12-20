"""Generate proposed topic metadata separately from review decisions."""
import json, hashlib, html
from collections import Counter

if __package__:
    from .catalog_io import Catalog, document, source_rows, ROOT
else:  # Keep direct invocation from the repository root working.
    from catalog_io import Catalog, document, source_rows, ROOT


def main():
    catalog = Catalog(ROOT)
    DEST = ROOT / "metadata"
    items = []
    for row in source_rows(catalog):
        uid = row["id"]
        doc = document(ROOT, row)
        category, topic = "نیاز به دسته‌بندی", ""
        if uid in catalog.articles:
            article = catalog.check_document(doc)
            classification = article["classification"]
            category, topic = classification["category"], classification["topic"]
        items.append(dict(id=uid,title=doc['title'],url=doc['url'],category=category,
                          topic=topic,flags=doc['flags'],review_blocks=doc['review_blocks'],
                          text_sha256=hashlib.sha256(doc['text'].encode()).hexdigest(),
                          status='pending_review',ready_for_index=False))
    if not items:
        raise ValueError("No local documents available")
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
            doc = document(ROOT, item)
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
