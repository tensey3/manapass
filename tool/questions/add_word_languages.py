"""単語の意味を、英語以外の言語（ドイツ語・ロシア語・スペイン語）でも作る。

使い方（add_furigana.py で assets/dict/words.json を作ったあとに実行する）:
    python tool/questions/add_word_languages.py <JMdict.gz のパス>

必要なもの（無料）:
    JMdict.gz … 多言語の和英辞書（EDRDG, CC BY-SA 4.0）。英語だけの JMdict_e.gz ではなく、全部の言語が入った方。
        http://ftp.edrdg.org/pub/Nihongo/JMdict.gz

やること:
    assets/dict/words_de.json / words_ru.json / words_es.json
        {見出し: 意味} 。words.json と同じ辞書の項目（英語の意味を取ったのと同じ項目）から、その言語の意味を取る。
        その言語の意味がない単語は入れない（アプリは英語の意味と「英語で表示しています」を出す）。
自分で訳したり、機械翻訳したりはしない（辞書にある意味だけを使う）。
"""
import gzip
import json
import re
import os
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WORDS = os.path.join(ROOT, 'assets', 'dict', 'words.json')
LANGS = {'de': 'ger', 'ru': 'rus', 'es': 'spa'}  # アプリの言語コード → JMdict の言語コード
MAX_MEANING = 70  # add_furigana.py と同じ：長すぎるときは、よく使う意味だけにする
MAX_LONG = 120  # それでも長いときは、ここで切る
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'


JAPANESE = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff]')


def clean(text):
    """辞書の書き込みを消す：{～する} などのメモ、「1)」の番号、空の ()。
    ほかの日本語の言葉を指しているもの（「(см.) ゆう【結う】」など）は、意味ではないので使わない。"""
    if JAPANESE.search(text):
        return ''
    text = re.sub(r'\{[^}]*\}', '', text)
    text = re.sub(r'(^|\s)\d+\)\s*', ' ', text)
    text = re.sub(r'\(\s*\)', '', text)
    return re.sub(r'\s+', ' ', text).strip(' ,;')


def meaning_in(entry, lang):
    """項目の意味を1つの文にする（意味のまとまり3つまで、それぞれ3語まで）。"""
    groups = []
    for sense in entry.findall('sense'):
        glosses = [clean(g.text) for g in sense.findall('gloss') if g.text and g.get(XML_LANG, 'eng') == lang]
        glosses = [g for g in glosses if g][:3]
        if glosses:
            groups.append(', '.join(glosses))
        if len(groups) == 3:
            break
    meaning = ''
    for gl in groups:
        if meaning and len(meaning) + len(gl) > MAX_MEANING:
            break
        meaning = gl if not meaning else meaning + '; ' + gl
    if len(meaning) > MAX_LONG:  # 1つの意味がとても長いとき：区切りのところで切る
        cut = max(meaning.rfind(';', 0, MAX_LONG), meaning.rfind(',', 0, MAX_LONG))
        meaning = (meaning[:cut] if cut > 20 else meaning[:MAX_LONG]).rstrip(' ,;') + '…'
    return meaning


def main(jmdict_path):
    with open(WORDS, encoding='utf-8') as f:
        words = json.load(f)
    out = {code: {} for code in LANGS}
    done = set()
    with gzip.open(jmdict_path, 'rb') as f:
        for _, el in ET.iterparse(f, events=('end',)):
            if el.tag != 'entry':
                continue
            forms = [k.text for k in el.findall('k_ele/keb')] + [r.text for r in el.findall('r_ele/reb')]
            todo = [w for w in forms if w in words and w not in done]
            # add_furigana.py と同じく、英語の意味がある最初の項目を使う
            if todo and meaning_in(el, 'eng') and el.findall('r_ele/reb'):
                for code, jm in LANGS.items():
                    m = meaning_in(el, jm)
                    if m:
                        for w in todo:
                            out[code][w] = m
                done.update(todo)
            el.clear()
    for code, table in out.items():
        path = os.path.join(ROOT, 'assets', 'dict', f'words_{code}.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(dict(sorted(table.items())), f, ensure_ascii=False, separators=(',', ':'))
        print(f'{code}: {len(table)}/{len(words)} 語 ({len(table) * 100 // len(words)}%) → {path}')


if __name__ == '__main__':
    main(sys.argv[1])
