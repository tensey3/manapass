"""extract_old.py で作った古い過去問（午前）を、アプリの assets/questions に入れる。

    python tool/questions/merge_old.py <extract_old.py の出力フォルダ>

何回やってもよい（前に入れた古い過去問の JSON と画像は消してから入れ直す）。
このあとで add_furigana.py → add_word_languages.py を実行する。
"""
import json
import os
import shutil
import sys

QDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'questions')
SEASON = {'a': 0, 'tokubetsu': 1, 'h': 2}  # 同じ年なら 秋 → 特別 → 春 の順（新しいほうが上）


def is_old(name):
    return '_am' in name


def main(src):
    index_path = os.path.join(QDIR, 'index.json')
    index = json.load(open(index_path, encoding='utf-8'))
    old = json.load(open(os.path.join(src, 'index_old.json'), encoding='utf-8'))['exams']
    # 前に入れたものを消す
    for name in os.listdir(QDIR):
        if name.endswith('.json') and is_old(name):
            os.remove(os.path.join(QDIR, name))
    img_dir = os.path.join(QDIR, 'img')
    for name in os.listdir(img_dir):
        if is_old(name):
            os.remove(os.path.join(img_dir, name))
    # 入れる（JSON と、JSON の中で使っている画像だけ）
    used = 0
    for exam in old:
        shutil.copy(os.path.join(src, exam['file']), os.path.join(QDIR, exam['file']))
        for q in json.load(open(os.path.join(src, exam['file']), encoding='utf-8')):
            names = [b['src'] for b in q['blocks'] if b['type'] == 'image']
            if q.get('choicesImage'):
                names.append(q['choicesImage'])
            for n in names:
                shutil.copy(os.path.join(src, 'img', n), os.path.join(img_dir, n))
                used += 1
    old.sort(key=lambda e: (-e['year'], SEASON[e['id'][7:-3]]))
    index['exams'] = [e for e in index['exams'] if not is_old(e['id'])] + old
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
    print(f'{len(old)} 回分、{sum(e["count"] for e in old)} 問、画像 {used} 枚を入れた')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1])
