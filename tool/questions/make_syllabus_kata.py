"""IPA のシラバス（基本情報・応用情報・ITパスポート、文字データの PDF）から、カタカナの言葉の一覧をつくる。
extract_old.py が「IT の言葉」として使う。

    python tool/questions/make_syllabus_kata.py <シラバスのフォルダ>

フォルダの syllabus_fe_ver9_2.pdf / syllabus_ap_ver7_2.pdf / syllabus_ip_ver6_5.pdf を読んで、
同じフォルダの syllabus_kata.txt に書く。

行の終わりで折り返された言葉（デフラグメンテーシ / ョン）は、前の行が右の端まで届いているときだけ
つなぐ。つながないと「データベ」「ルプ」のような切れはしが言葉として入ってしまい、
読み違い（データへアクセス → データベアクセス）を見のがす。
"""
import os
import re
import sys

import pymupdf

NAMES = ['syllabus_fe_ver9_2.pdf', 'syllabus_ap_ver7_2.pdf', 'syllabus_ip_ver6_5.pdf']


def main(folder):
    words = set()
    for name in NAMES:
        doc = pymupdf.open(os.path.join(folder, name))
        lines = []  # (文字, 右の端, ページの幅)
        for page in doc:
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    s = ''.join(sp['text'] for sp in line['spans']).strip()
                    # ページ番号と著作権の行はとばす（ページをまたいでつなぐため）
                    if not s or re.fullmatch(r'-\s*\d+\s*-', s) or s.startswith('Copyright'):
                        continue
                    lines.append((s, line['bbox'][2], page.rect.width))
        text = ''
        prev = None
        for s, right, width in lines:
            wrapped = (prev is not None and prev[1] > prev[2] * 0.80
                       and re.search(r'[ァ-ヶー]$', text) and re.match(r'[ァ-ヶー]', s))
            text += s if wrapped else '\n' + s
            prev = (s, right, width)
        words.update(re.findall(r'[ァ-ヶ][ァ-ヶー]+', text))
    out = os.path.join(folder, 'syllabus_kata.txt')
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sorted(words)) + '\n')
    print(len(words), 'words ->', out)


if __name__ == '__main__':
    main(sys.argv[1])
