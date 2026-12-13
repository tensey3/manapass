"""extract_pm.py で作った古い過去問（午後の 問1・問8 を空欄ごとに分けたもの）を、アプリの assets/questions に入れる。

    python tool/questions/merge_pm.py <extract_pm.py の出力フォルダ>

何回やってもよい（前に入れた午後の JSON と画像は消してから入れ直す）。
このあとで add_furigana.py → add_word_languages.py を実行する。
"""
import json
import os
import shutil
import sys

QDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'questions')
SEASON = {'a': 0, 'tokubetsu': 1, 'h': 2}  # 同じ年なら 秋 → 特別 → 春 の順（新しいほうが上）


def is_pm(name):
    return '_pm' in name


def main(src):
    index_path = os.path.join(QDIR, 'index.json')
    index = json.load(open(index_path, encoding='utf-8'))
    pm = [e for e in json.load(open(os.path.join(src, 'index_pm.json'), encoding='utf-8'))['exams'] if e['count']]
    # 前に入れたものを消す
    for name in os.listdir(QDIR):
        if name.endswith('.json') and is_pm(name):
            os.remove(os.path.join(QDIR, name))
    img_dir = os.path.join(QDIR, 'img')
    for name in os.listdir(img_dir):
        if is_pm(name):
            os.remove(os.path.join(img_dir, name))
    # 入れる（JSON と、JSON の中で使っている画像だけ。同じ画像を何問かで使うので1回だけ数える）
    used = set()
    for exam in pm:
        shutil.copy(os.path.join(src, exam['file']), os.path.join(QDIR, exam['file']))
        for q in json.load(open(os.path.join(src, exam['file']), encoding='utf-8')):
            names = [b['src'] for b in q['blocks'] if b['type'] == 'image']
            if q.get('choicesImage'):
                names.append(q['choicesImage'])
            for n in names:
                if n not in used:
                    shutil.copy(os.path.join(src, 'img', n), os.path.join(img_dir, n))
                    used.add(n)
    pm.sort(key=lambda e: (-e['year'], SEASON[e['id'][7:-3]]))
    index['exams'] = [e for e in index['exams'] if not is_pm(e['id'])] + pm
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print(f'{len(pm)} 回分、{sum(e["count"] for e in pm)} 問、画像 {len(used)} 枚を入れた')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1])
