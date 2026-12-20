"""Build review drafts only. Run: python -m knowledge.chunk_articles"""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from rag.embeddings import MAX_TOKENS, MODEL_NAME, MODEL_REVISION, get_model

if __package__:
    from .catalog_io import Catalog, document, source_rows
else:
    from catalog_io import Catalog, document, source_rows

ROOT = Path(__file__).resolve().parent
LIMIT = min(320, MAX_TOKENS)

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def digest(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def pieces(text, count):
    """Split only oversized paragraphs. Never silently truncate."""
    while count(text) > LIMIT:
        lo, hi = 1, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if count(text[:mid]) <= LIMIT:
                lo = mid
            else:
                hi = mid - 1
        cut = lo
        for pattern in (r'(?<=[.!؟؛…])\s+', r'\s+'):
            ends = [m.end() for m in re.finditer(pattern,text[:lo])]
            if ends and ends[-1] >= lo//2:
                cut = ends[-1]
                break
        yield text[:cut]
        text = text[cut:]
    if text:
        yield text

def build(root, count):
    catalog = Catalog(root)
    meta = root/'metadata'
    topics = read(meta/'topics.suggested.json')
    pilot = meta / 'pilot_review.json'
    if not pilot.exists() and any(not t['url'].startswith('manual:') for t in topics):
        raise ValueError('Missing pilot decisions. Run python -m knowledge.review_pilot')
    decisions = read(pilot) if pilot.exists() else {}
    allowed = {r['id'] for r in source_rows(catalog)}
    if len(topics)!=len(allowed) or {t['id'] for t in topics}!=allowed or not set(decisions)<=allowed:
        raise ValueError('Check topics, manifest and review IDs')
    chunks, excluded = [], {}
    for topic in topics:
        uid = topic['id']
        if not re.fullmatch('FA-[0-9a-f]{12}', uid):
            raise ValueError(uid)
        d = document(root, topic)
        if uid in catalog.articles:
            classification = catalog.check_document(d)['classification']
            if any(topic[key] != classification[key] for key in ('category', 'topic')):
                raise ValueError('Run knowledge.categorize_articles again: ' + uid)
        sha = digest(d['text'])
        if sha!=topic['text_sha256'] or d['id']!=uid or d['url']!=topic['url']:
            raise ValueError('Article changed: '+uid)
        blocks = dict(zip(d['source_blocks'],d['text'].split('\n\n'),strict=True))
        if len(blocks)!=len(d['source_blocks']):
            raise ValueError('Duplicate block IDs: '+uid)
        skip = set()
        if uid in decisions:
            item = decisions[uid]
            if (item['text_sha256']!=sha or item['id']!=uid or item['url']!=d['url']
                or item['text']!='\n'.join(blocks[n] for n in item['blocks'])):
                raise ValueError('Review no longer matches: '+uid)
            if item['decision']!='local_test':
                skip.update(item['blocks'])
                excluded[uid]=sorted(skip)
        pending=[]
        def flush():
            if not pending:
                return
            ids=list(dict.fromkeys(n for n,_ in pending))
            text=''.join(s for _,s in pending).strip()
            size=count(text)
            if not text or size>LIMIT:
                raise ValueError('Invalid draft: '+uid)
            hits=[k for k,v in d['review_blocks'].items() if set(ids).intersection(v)]
            chunks.append(dict(id=uid+'-'+digest(str(ids)+text)[:16], source_id=uid,
                source_sha256=sha, url=d['url'],title=d['title'],category=topic['category'],
                topic=topic['topic'],blocks=ids,text=text,tokens=size,flags=hits,
                article_flags=d['flags'],status='pending_review',ready_for_index=False))
            pending.clear()
        prev=None
        start=len(chunks)
        for n,paragraph in blocks.items():
            if n in skip:
                flush()
                continue
            if prev is not None and n!=prev+1:
                flush()
            prev=n
            for part in pieces(paragraph,count):
                sep='\n\n' if pending and n!=pending[-1][0] else ''
                if pending and count(''.join(s for _,s in pending)+sep+part)>LIMIT:
                    flush()
                    sep=''
                pending.append((n,sep+part))
        flush()
        compact=lambda s: ''.join(s.split())
        expected=''.join(compact(p) for n,p in blocks.items() if n not in skip)
        if expected!=''.join(compact(c['text']) for c in chunks[start:]):
            raise ValueError('Missing or duplicated text: '+uid)
    return chunks,excluded

def main():
    tokenizer=get_model().tokenizer
    def count(s):
        return len(tokenizer('passage: '+s.strip(),truncation=False,add_special_tokens=True,
                             verbose=False)['input_ids'])
    chunks,excluded=build(ROOT,count)
    counts=Counter(c['source_id'] for c in chunks)
    summary=dict(articles=len(counts), chunks=len(chunks), longest=max(c['tokens'] for c in chunks),
                 limit=LIMIT, excluded=excluded, ready=0,model=MODEL_NAME,revision=MODEL_REVISION,
                 by_article=dict(counts))
    out=ROOT/'review'/'chunks_v1'
    out.mkdir(exist_ok=True,parents=True)
    for name,obj in [('drafts.json',chunks),('report.json',summary)]:
        path=out/name
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
        tmp.replace(path)
    print('Articles:',len(counts),'Draft chunks:',len(chunks))
    print('Longest:',summary['longest'],'Limit:',LIMIT)
    print('Excluded blocks:',sum(map(len,excluded.values())),'Ready: 0')
    print('Report:',out/'report.json')

if __name__=='__main__':
    main()
