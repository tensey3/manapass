"""古い過去問（午前）の中で、別の年にも同じ問題が出ているものを見つけて印をつける。

    python tool/questions/dedupe_old.py <PDFフォルダ> <作業フォルダ> <出力フォルダ>

extract_old.py のあとで実行する。同じ問題のうち1つだけを「元」にして、ほかには
"sameAs": "<元の問題ID>" を書く。アプリは sameAs のある問題を模擬試験・ランダムクイズに
出さない（試験ごとの問題一覧には全部出る）。
元に選ぶのは: 新しい公開問題（手で入れた文字の問題）> 文字になっている部分が多いもの > 新しい年。

比べ方: どの問題も（画像になった問題でも）OCR の生の文字を持っているので、
記号や空白を消してから 3 文字ずつの組の重なり（Jaccard）で比べる。
重なりが MATCH 以上で、正解の記号も同じなら同じ問題とする。
NEAR〜MATCH のものは <作業フォルダ>/dedupe_report.json に出す（目で確かめる用）。
"""
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_old as ex  # noqa: E402
import pymupdf  # noqa: E402

QDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'questions')
MATCH = 0.80
NEAR = 0.60
SEASON = {'a': 2, 'tokubetsu': 1, 'h': 0}  # 同じ年なら 秋 が新しい


def norm(s):
    s = unicodedata.normalize('NFKC', s)
    s = s.replace('工', 'エ').replace('ェ', 'エ')
    return ''.join(c for c in s if c.isalnum()).lower()


def grams(s):
    return {s[i:i + 3] for i in range(len(s) - 2)}


def raw_texts(eid, work_dir, pdf_dir):
    """問題番号 → A の読み取りの生の文字（「問n」を除く）"""
    work = os.path.join(work_dir, eid)
    data = json.load(open(os.path.join(work, 'A.json'), encoding='utf-8-sig'))
    pdf = pymupdf.open(os.path.join(pdf_dir, f'{eid}_fe_am_qs.pdf'))
    pages = [ex.Page(data.get(f'p{i + 1:02d}.png', []), os.path.join(work, 'A', f'p{i + 1:02d}.png'), 1)
             for i in range(pdf.page_count)]
    out = {}
    for n, parts in ex.split_questions(pages):
        t = ''.join(pages[p].rows[i].text() for (p, a, e) in parts for i in range(a, e))
        out[n] = re.sub(r'^問\s*\d+', '', norm(t))
    return out


def age(qid):
    """新しいほど大きい"""
    m = re.match(r'(\d{4})([a-z]\d\d)?([a-z]+)_am', qid)
    if not m:
        return (9999, 9)
    season = qid[7:qid.index('_am')]
    return (int(m.group(1)), SEASON.get(season, 0))


def main(pdf_dir, work_dir, out_dir):
    old = json.load(open(os.path.join(out_dir, 'index_old.json'), encoding='utf-8'))['exams']
    qs = {}       # id → 問題
    text = {}     # id → 比べる文字
    where = {}    # id → ファイル
    for exam in old:
        eid = exam['id'][:-3]
        raw = raw_texts(eid, work_dir, pdf_dir)
        for q in json.load(open(os.path.join(out_dir, exam['file']), encoding='utf-8')):
            q.pop('sameAs', None)
            qs[q['id']] = q
            text[q['id']] = raw.get(q['number'], '')
            where[q['id']] = exam['file']
        print('読んだ', eid, flush=True)
    new_ids = set()
    index = json.load(open(os.path.join(QDIR, 'index.json'), encoding='utf-8'))
    for exam in index['exams']:
        if '_am' in exam['id'] or exam['subject'] != '科目A':
            continue
        for q in json.load(open(os.path.join(QDIR, exam['file']), encoding='utf-8')):
            qid = str(q['id'])
            qs[qid] = q
            new_ids.add(qid)
            text[qid] = norm(q.get('question', '') + ''.join(q.get('choices', [])))
            if 'answerIndex' not in q:
                q['answerIndex'] = 'アイウエ'.index(q['answer']) if q.get('answer') in list('アイウエ') else None

    g = {k: grams(v) for k, v in text.items() if len(v) >= 20}
    inv = defaultdict(list)
    for k, s in g.items():
        for x in s:
            inv[x].append(k)
    ids = list(g)
    parent = {k: k for k in qs}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    matches, near, ans_differ = [], [], []
    for k in ids:
        shared = defaultdict(int)
        for x in g[k]:
            if len(inv[x]) > 200:
                continue  # どの問題にもある組は数えない
            for o in inv[x]:
                if o > k:
                    shared[o] += 1
        for o, c in shared.items():
            j = c / len(g[k] | g[o])
            if j < NEAR:
                continue
            if k in new_ids and o in new_ids:
                continue
            same_ans = qs[k].get('answerIndex') == qs[o].get('answerIndex')
            row = (round(j, 3), k, o)
            if j >= MATCH and same_ans:
                matches.append(row)
                parent[find(k)] = find(o)
            elif j >= MATCH:
                ans_differ.append(row)
            else:
                near.append(row)

    def score(qid):
        q = qs[qid]
        if qid in new_ids:
            return (3, 0, (9999, 9))
        text_parts = int(any(b.get('type') == 'text' for b in q['blocks'])) + int(all(q['choices']))
        return (text_parts, 0, age(qid))

    groups = defaultdict(list)
    for k in qs:
        groups[find(k)].append(k)
    marked = 0
    for members in groups.values():
        if len(members) < 2:
            continue
        main_id = max(members, key=score)
        for m in members:
            if m != main_id and m not in new_ids:
                qs[m]['sameAs'] = main_id
                marked += 1
    for exam in old:
        out = [q for q in qs.values() if where.get(q['id']) == exam['file']]
        out.sort(key=lambda q: q['number'])
        with open(os.path.join(out_dir, exam['file']), 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    look = {i for row in near + ans_differ + [m for m in matches if m[0] < 0.9] for i in row[1:]}
    rep = {
        'texts': {i: text[i][:120] for i in sorted(look)},
        'matches_below_0.9': sorted([m for m in matches if m[0] < 0.9]),
        'groups': [sorted(m) for m in groups.values() if len(m) > 1],
        'near': sorted(near, reverse=True),
        'match_but_answer_differs': sorted(ans_differ, reverse=True),
    }
    with open(os.path.join(work_dir, 'dedupe_report.json'), 'w', encoding='utf-8') as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    print(f'同じ問題の組 {len(rep["groups"])}、sameAs をつけた問題 {marked}、'
          f'新しい公開問題と同じもの {sum(1 for m in rep["groups"] if new_ids & set(m))}、'
          f'似ているが別とした {len(near)}、文は同じで正解が違う {len(ans_differ)}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(*sys.argv[1:4])
