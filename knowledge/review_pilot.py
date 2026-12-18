"""Review three excerpts for local retrieval tests only."""
from pathlib import Path
import hashlib, json, os

ROOT = Path(__file__).resolve().parent
PICKS = [
    ('FA-ec764f9dbff2', [84,85,86], 'چطور پیشرفت‌های کوچیک خودم رو ببینم؟'),
    ('FA-606076aeef29', [77,78], 'پروژه‌ام بزرگه و شروعش رو عقب می‌ندازم. از کجا شروع کنم؟'),
    ('FA-5aeb30288554', [65], 'وقتی کار می‌کنم اعلان‌های گوشی حواسم رو پرت می‌کنن.'),
]

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    meta = ROOT/'metadata'
    topics = {t['id']:t for t in read(meta/'topics.suggested.json')}
    dest = meta/'pilot_review.json'
    decisions = read(dest) if dest.exists() else {}
    batch = []
    for uid, numbers, query in PICKS:
        t = topics[uid]
        d = read(ROOT/'processed'/'clean_v1'/(uid+'.json'))
        digest = hashlib.sha256(d['text'].encode()).hexdigest()
        if d['id']!=uid or digest!=t['text_sha256'] or d['url']!=t['url']:
            raise ValueError('Source mismatch: '+uid)
        blocks = dict(zip(d['source_blocks'], d['text'].split('\n\n'), strict=True))
        text = '\n'.join(blocks[n] for n in numbers)
        batch.append(dict(id=uid,topic=t['topic'],url=t['url'],blocks=numbers,text=text,
                          text_sha256=digest,query=query,ready_for_index=False))
    choices = {'1':'local_test','2':'skip','3':'pending'}
    for idx, item in enumerate(batch,1):
        print(f"\n[{idx}/3] {item['topic']}  {item['blocks']}")
        print(item['url'], '\n', item['text'], '\n\nپرسش آزمایشی:',item['query'])
        print('1 = Use for local test | 2 = Skip | 3 = Decide later')
        answer=input('Choice: ').strip()
        while answer not in choices:
            answer=input('Enter 1, 2 or 3: ').strip()
        decisions[item['id']] = dict(item, decision=choices[answer])
        tmp=dest.with_suffix('.tmp')
        tmp.write_text(json.dumps(decisions,ensure_ascii=False,indent=2),encoding='utf-8')
        os.replace(tmp,dest)
    for label in choices.values():
        print(label, sum(decisions[t['id']]['decision']==label for t in batch))
    print('Saved:',dest)

if __name__=='__main__':
    main()
