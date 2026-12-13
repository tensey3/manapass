"""平成21〜令和元年度（2009〜2019）の基本情報 午前の過去問を、IPA の PDF（スキャン画像）から作る。

    python tool/questions/extract_old.py <PDFフォルダ> <作業フォルダ> <出力フォルダ> [試験ID ...]

PDF フォルダには IPA の <試験ID>_fe_am_qs.pdf と <試験ID>_fe_am_ans.pdf を置く
（例: 2019r01a_fe_am_qs.pdf）。試験IDを省くと、フォルダの全部をやる。

字の読み取りは Windows に入っている OCR（ocr_pages.ps1）。読み間違いがあっても
アプリに間違った文が出ないように、次の確認に1つでも引っかかった部分は
「PDF から切り出した画像」にする（画像なら字の間違いは起きない）。
  1. ページを2つの大きさで読み、同じ文にならなければ画像
  2. 文字として読めなかった黒い部分（抜けた字・式・図）が行に残っていたら画像
  3. カタカナの言葉が辞書（JMdict）にない・形態素解析で未知語が出たら画像
  4. 使わないはずの記号が混じっていたら画像
正解は IPA の解答 PDF（文字データがある）からそのまま取る。

出力: <出力フォルダ>/<試験ID>_am.json、img/ の画像、report_<試験ID>.json（どこが画像になったかとその理由）
"""
import gzip
import json
import os
import re
import subprocess
import sys
import unicodedata

import fugashi
import numpy as np
import pymupdf
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OCR_PS1 = os.path.join(HERE, 'ocr_pages.ps1')
JMDICT = os.path.join(os.path.expanduser('~'), 'Desktop', 'fe_pdfs', 'dict', 'JMdict_e.gz')

# 3つの読み取りの大きさ（ページの横幅のピクセル数）
WIDTHS = {'A': 2900, 'B': 2200, 'C': 3600}
# アプリの画像は 200dpi 相当（QuestionImage の _scale と合わせてある）
OUT_DPI = 200

LABELS = 'アイウエ'
LABEL_CHARS = ('ア', 'イ', 'ウ', 'エ', '工', 'ェ')

# ---------------------------------------------------------------- 試験名


def exam_title(eid):
    """2019r01a → ('令和元年度 秋期', 2019)"""
    year = int(eid[:4])
    if eid[4] == 'r':
        era = '令和元年度'
    else:
        era = f'平成{int(eid[5:7])}年度'
    rest = eid[7:]
    season = {'h': '春期', 'a': '秋期', 'tokubetsu': '特別試験'}[rest]
    return f'{era} {season}', year


# ---------------------------------------------------------------- 正解


def read_answers(path):
    text = ''.join(p.get_text() for p in pymupdf.open(path))
    toks = [t.strip() for t in text.split('\n') if t.strip()]
    ans = {}
    for i, t in enumerate(toks[:-1]):
        m = re.fullmatch(r'問\s*(\d+)', t)
        if m and toks[i + 1] in LABELS and len(toks[i + 1]) == 1:
            ans[int(m.group(1))] = LABELS.index(toks[i + 1])
    return ans


# ---------------------------------------------------------------- 画像と OCR


def render_and_ocr(pdf, work):
    doc = pymupdf.open(pdf)
    for tag, width in WIDTHS.items():
        d = os.path.join(work, tag)
        os.makedirs(d, exist_ok=True)
        for i, page in enumerate(doc):
            path = os.path.join(d, f'p{i + 1:02d}.png')
            if not os.path.exists(path):
                z = width / page.rect.width
                page.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace=pymupdf.csGRAY).save(path)
        out = os.path.join(work, tag + '.json')
        if not os.path.exists(out):
            subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', OCR_PS1,
                            os.path.abspath(d), os.path.abspath(out)], check=True)
    return doc.page_count


# ---------------------------------------------------------------- 文字の直し・確認

KATA = re.compile(r'[ァ-ヶー]')
SMALL = 'ァィゥェォッャュョヮ'
# 形の似た字（カタカナ ⇔ 漢字・ひらがな）
KATA_LIKE = {'工': 'エ', '一': 'ー', '口': 'ロ', '力': 'カ', '夕': 'タ', '卜': 'ト', '二': 'ニ', '八': 'ハ',
             'へ': 'ヘ', 'べ': 'ベ', 'ぺ': 'ペ', 'り': 'リ', '-': 'ー', '－': 'ー', '―': 'ー', 'ｰ': 'ー'}
NOT_KATA = {'エ': '工', 'ロ': '口', 'カ': '力', 'タ': '夕', 'ニ': '二', 'ハ': '八', 'ヘ': 'へ', 'ベ': 'べ', 'ペ': 'ぺ',
            'リ': 'り', 'ー': '一'}
# 読み違いやすい字の組（重さ 1 = よくある、2 = ときどき）
_PAIRS1 = [('ブ', 'プ'), ('ビ', 'ピ'), ('ベ', 'ペ'), ('ボ', 'ポ'), ('バ', 'パ'), ('イ', 'ィ'), ('ア', 'ァ'), ('エ', 'ェ'),
           ('オ', 'ォ'), ('ウ', 'ゥ'), ('ツ', 'ッ'), ('ヤ', 'ャ'), ('ユ', 'ュ'), ('ヨ', 'ョ')]
_PAIRS2 = [('ハ', 'バ'), ('ハ', 'パ'), ('ヒ', 'ビ'), ('ヒ', 'ピ'), ('フ', 'ブ'), ('フ', 'プ'), ('ヘ', 'ベ'), ('ヘ', 'ペ'),
           ('ホ', 'ボ'), ('ホ', 'ポ'), ('ソ', 'ン'), ('シ', 'ツ'), ('ク', 'グ'), ('ト', 'ド'), ('テ', 'デ'), ('ス', 'ズ'),
           ('サ', 'ザ'), ('タ', 'ダ'), ('カ', 'ガ'), ('キ', 'ギ'), ('ケ', 'ゲ'), ('コ', 'ゴ'), ('セ', 'ゼ'), ('シ', 'ジ'),
           ('ソ', 'ゾ'), ('チ', 'ヂ'), ('ツ', 'ヅ'), ('ウ', 'ヴ'), ('ー', 'ン'), ('ク', 'ケ'), ('ワ', 'ク')]
CONFUSE = [(a, b, 1) for a, b in _PAIRS1] + [(b, a, 1) for a, b in _PAIRS1] + \
          [(a, b, 2) for a, b in _PAIRS2] + [(b, a, 2) for a, b in _PAIRS2]
# 別の言葉に読み違えやすい組（濁点・半濁点・小さい字・よく似た形）
_AMB = _PAIRS1 + [(a, b) for a, b in _PAIRS2 if (a, b) not in (('ー', 'ン'), ('ク', 'ケ'), ('ワ', 'ク'))]
AMBIG = [(a, b, 1) for a, b in _AMB] + [(b, a, 1) for a, b in _AMB]
# 形の似た漢字（スキャンで読み違えやすい組）
_KANJI_GROUPS = ['間問聞', '人入八', '未末', '士土', '己已巳', '日曰', '千干', '刀力', '大太犬', '王玉主', '天夫', '失矢',
                 '特持待', '積績', '析折', '徴微', '治冶', '候侯', '復複', '側測則', '理埋', '輸輪', '識織職', '険検験',
                 '貸貨', '達違', '低底', '核該', '値植', '技枝', '設説', '計討', '話活', '例列', '制製', '提堤', '因困',
                 '原源', '性姓', '仕任', '住佳', '体休', '使便', '代伐']
KANJI_ALT = {}
for _g in _KANJI_GROUPS:
    for _a in _g:
        KANJI_ALT.setdefault(_a, set()).update(_b for _b in _g if _b != _a)
SMALL_LARGE = {(a, b) for a, b in _PAIRS1 if a not in 'ブビベボバ'}  # (イ, ィ) など
OK_CHARS = re.compile(r'[぀-ゟ゠-ヿ一-鿿々'
                      r'A-Za-z0-9 ，。、・：；？！（）「」『』［］｛｝〔〕＜＞＝＋－×÷／％＃＆＊～〜“”〇'
                      r'.,:;()\[\]{}<>=+\-*/%#&\'"…〃々ー]')


def spelling_variant(a, b):
    """a と b が、小さい字か大きい字か（ェ / エ）だけのちがいか"""
    return len(a) == len(b) and all(x == y or (x, y) in SMALL_LARGE or (y, x) in SMALL_LARGE for x, y in zip(a, b))


def is_kata(c):
    return bool(c) and bool(KATA.match(c))


class Checker:
    def __init__(self):
        self.tagger = fugashi.Tagger()
        self.kata = set()
        with gzip.open(JMDICT, 'rt', encoding='utf-8') as f:
            for m in re.finditer(r'<(?:keb|reb)>([^<]+)</', f.read()):
                w = m.group(1)
                if all(is_kata(c) or c == '・' for c in w):
                    for part in w.split('・'):
                        if len(part) >= 2:
                            self.kata.add(part)
        # 英字の言葉: IPA のシラバスと新しい試験の PDF（文字データ）と、手で入れた新しい問題に出てくるもの
        # （make_ascii_list でつくる。大文字・小文字も区別する: pc・os・web は PC・OS・Web の読み違い）
        self.ascii = set(open(os.path.join(os.path.dirname(JMDICT), 'syllabus_ascii.txt'),
                              encoding='utf-8').read().split())
        self.trusted = set()
        self.exam = set()  # 新しい試験の問題に出てくるカタカナ語（書き方がいちばん確か）
        # IPA のシラバス（基本情報・応用情報・ITパスポート、文字データの PDF）のカタカナ語
        syl = os.path.join(os.path.dirname(JMDICT), 'syllabus_kata.txt')
        for w in open(syl, encoding='utf-8').read().split():
            self.kata.add(w)
            self.trusted.add(w)
        # 新しい試験の問題（文字データの PDF から作った、正しい文）のカタカナ語も入れる
        qdir = os.path.join(HERE, '..', '..', 'assets', 'questions')
        for name in os.listdir(qdir):
            if name.endswith('.json') and name != 'index.json' and '_am' not in name and '_pm' not in name:
                for q in json.load(open(os.path.join(qdir, name), encoding='utf-8')):
                    # 古い試験（このスクリプトと extract_pm.py で作ったもの）は入れない
                    for t in [q['question']] + q['choices']:
                        for w in re.findall(r'[ァ-ヶー]{2,}', t):
                            self.kata.add(w)
                            self.trusted.add(w)
                            self.exam.add(w)
        # IT の言葉の一部になっている字の並び（タイム は リアルタイム・タイムスタンプ の中にある）
        self.inside = set()
        for w in self.trusted:
            for i in range(len(w)):
                for j in range(i + 2, len(w) + 1):
                    self.inside.add(w[i:j])

    def pieces(self, run):
        """カタカナの続きを辞書の言葉（2字以上）に分けたときの、いちばん少ない数（分けられなければ None）"""
        n = len(run)
        best = [0] + [None] * n
        for i in range(n):
            if best[i] is None:
                continue
            for j in range(i + 2, n + 1):
                if self.allowed(run[i:j]) and (best[j] is None or best[i] + 1 < best[j]):
                    best[j] = best[i] + 1
        return best[n]

    def allowed(self, w):
        """分けたときの1つの言葉として使ってよいか（2字の言葉は IT の言葉だけ。サイ+ドベ のようなおかしな分け方を防ぐ）"""
        return w in self.trusted or (len(w) >= 3 and w in self.kata)

    def kata_ok(self, run):
        return self.pieces(run) is not None

    def split_kata(self, run):
        """いちばん少ない数に分けた言葉のリスト（分けられなければ None）"""
        n = len(run)
        best = [(0, [])] + [None] * n
        for i in range(n):
            if best[i] is None:
                continue
            for j in range(i + 2, n + 1):
                if self.allowed(run[i:j]) and (best[j] is None or best[i][0] + 1 < best[j][0]):
                    best[j] = (best[i][0] + 1, best[i][1] + [run[i:j]])
        return best[n][1] if best[n] else None

    def settle_piece(self, piece):
        """読み違いで別の言葉にも読める言葉（パケット/バケット）は、IT の言葉のほうにする。
        どちらとも決められなければ None"""
        alts = {piece}
        for i, c in enumerate(piece):
            for x, y, _ in AMBIG:
                if c == x:
                    v = piece[:i] + y + piece[i + 1:]
                    if v in self.kata:
                        alts.add(v)
        if len(alts) == 1:
            return piece
        # IT の言葉（新しい試験の問題文・IPA のシラバスに出てくる言葉）がちょうど1つならそれ
        sure = [w for w in alts if w in self.trusted]
        if len(sure) == 1:
            return sure[0]
        # ここから先は、同じ言葉の書き方のちがい（小さい字か大きい字かだけ: ソフトウェア / ソフトウエア）のときだけ。
        # 別の言葉どうし（パス / バス、プレース / ブレース）は決めない（画像にする）
        if not all(spelling_variant(piece, w) for w in alts):
            return None
        if len(sure) > 1:
            # 新しい試験の問題で使っている書き方にする
            sure = [w for w in sure if w in self.exam]
        if not sure:
            # IT の言葉の中に出てくる書き方にする（ロイヤリティ / ロイヤリテイ）
            sure = [w for w in alts if w in self.inside]
        return sure[0] if len(sure) == 1 else None

    def fix_kata_run(self, run):
        """読み違いの直し方を順位づけて、いちばんよいものが1つだけならそれにする。
        点数 = 言葉の数 x 2 + 直した重さ（ブ⇔プ・小さい字は 1、ほかは 2、2か所まで）"""
        cands = {}

        def score(text, cost):
            k = self.pieces(text)
            if k is not None:
                sc = k * 2 + cost
                if text not in cands or sc < cands[text]:
                    cands[text] = sc
        score(run, 0)
        opts = []
        for i, c in enumerate(run):
            for x, y, w in CONFUSE:
                if c == x:
                    opts.append((i, y, w))
        score_one = []
        for i, y, w in opts:
            r1 = run[:i] + y + run[i + 1:]
            score(r1, w)
            score_one.append((i, r1, w))
        for i, r1, w in score_one:
            for i2, y2, w2 in opts:
                if i2 > i:
                    score(r1[:i2] + y2 + r1[i2 + 1:], w + w2)
        # 先頭・最後の字がひらがな・漢字の読み違い（立上リエッジ → 立上りエッジ、データヘ → データへ）
        edge = []
        if run[0] in NOT_KATA and len(run) > 2:
            k = self.pieces(run[1:])
            if k is not None:
                edge.append((NOT_KATA[run[0]] + run[1:], k * 2 + 1))
        if run[-1] in 'ヘベペリ' and len(run) > 2:
            k = self.pieces(run[:-1])
            if k is not None:
                edge.append((run[:-1] + NOT_KATA[run[-1]], k * 2 + 1))
        # まん中のヘが、言葉と言葉の間の「へ」（データへアクセス → データヘアクセス と読まれたもの）
        for i in range(2, len(run) - 2):
            if run[i] == 'ヘ':
                kl, kr = self.pieces(run[:i]), self.pieces(run[i + 1:])
                if kl is not None and kr is not None:
                    edge.append((run[:i] + 'へ' + run[i + 1:], (kl + kr) * 2 + 1))
        for t, sc in edge:
            if t not in cands or sc < cands[t]:
                cands[t] = sc
        if not cands:
            return None
        best = min(cands.values())
        top = [t for t, sc in cands.items() if sc == best]
        return top[0] if len(top) == 1 else None

    def fix(self, s):
        """よくある読み違いを直す。直せない・怪しいときは (文, 理由) の理由に入れる"""
        s = unicodedata.normalize('NFKC', s)
        # NFKC で半角になった記号を、日本語の中では全角に戻す
        s = re.sub(r'(?<=[^\x00-\x7F]),|,(?=[^\x00-\x7F])', '，', s)
        s = re.sub(r'(?<=[^\x00-\x7F])\(|\((?=[^\x00-\x7F])', '（', s)
        s = re.sub(r'(?<=[^\x00-\x7F])\)|\)(?=[^\x00-\x7F])', '）', s)
        s = s.replace('､', '、').replace('｡', '。')
        chars = list(s)
        # カタカナの隣にある、カタカナに似た漢字・ひらがな → カタカナ
        for _ in range(2):
            for i, c in enumerate(chars):
                if c in KATA_LIKE:
                    prev = chars[i - 1] if i else ''
                    nxt = chars[i + 1] if i + 1 < len(chars) else ''
                    if (is_kata(prev) and prev != 'ー') or (is_kata(nxt) and nxt != 'ー' and c != 'へ' and c != 'り'):
                        if c in '一-－―ｰ' and not is_kata(prev):
                            continue
                        chars[i] = KATA_LIKE[c]
        # カタカナの言葉の頭の小さい字 → 大きい字（ェッジ → エッジ）
        for i, c in enumerate(chars):
            if c in SMALL and not is_kata(chars[i - 1] if i else ''):
                chars[i] = chr(ord(c) + 1)
        # 前後がカタカナでない1字のカタカナ（上リ → 上り、能カ → 能力）
        for i, c in enumerate(chars):
            prev = chars[i - 1] if i else ''
            nxt = chars[i + 1] if i + 1 < len(chars) else ''
            if c in NOT_KATA and not is_kata(prev) and not is_kata(nxt):
                if c == 'エ' and not re.match(r'[一-鿿]', nxt):
                    continue
                if c == 'ー':
                    continue
                chars[i] = NOT_KATA[c]
        s = ''.join(chars)
        # カタカナの言葉を辞書で確かめる
        problems = []

        def kata_sub(m):
            run = m.group(0)
            fixed = self.fix_kata_run(run)
            if fixed is None:
                problems.append('辞書にないカタカナ: ' + run)
                return run
            # 直したあとの言葉それぞれが、別の言葉と読み違えやすくないか
            # （まん中に「へ」が入ったときは、その前とあとを別々に確かめる）
            return 'へ'.join(settle(part) for part in fixed.split('へ'))

        def settle(fixed):
            if not fixed:
                return fixed
            head = ''
            body = fixed
            if not is_kata(body[0]):
                head, body = body[0], body[1:]
            tail = ''
            if body and not is_kata(body[-1]):
                body, tail = body[:-1], body[-1]
            parts = self.split_kata(body) or []
            out = []
            for piece in parts:
                got = self.settle_piece(piece)
                if got is None:
                    problems.append('まぎらわしいカタカナ: ' + piece)
                    got = piece
                out.append(got)
            return head + ''.join(out) + tail if parts else fixed
        # ひらがなの「へ」のあとのカタカナが、ヘ をつけると言葉になる（倫理へルプライン = ヘルプライン の読み違い）
        for m in re.finditer(r'(?<![ァ-ヶー])へ([ァ-ヶ][ァ-ヶー]*)', s):
            if self.kata_ok('ヘ' + m.group(1)):
                problems.append('へ のあとのカタカナ: へ' + m.group(1))
        s = re.sub(r'[ァ-ヶ][ァ-ヶー]+', kata_sub, s)
        stack = []
        pairs = {'）': '（', ')': '(', '」': '「', '』': '『', '］': '［', ']': '[', '”': '“'}
        for c in s:
            if c in '（(「『［[“':
                stack.append(c)
            elif c in pairs:
                if not stack or stack.pop() != pairs[c]:
                    stack.append('x')
                    break
        if stack:
            problems.append('かっこが合わない')
        bad = [c for c in s if not OK_CHARS.match(c)]
        if bad:
            problems.append('使わない記号: ' + ''.join(bad))
        # 英字の言葉は、IPA の文書に出てくるものだけ（MIME → MME、1 GHz → IGIIz を防ぐ）
        words = re.findall(r'[A-Za-z]+(?:/[A-Za-z]+)*', s)
        for w in words:
            for part in [w] + (w.split('/') if '/' in w else []):
                if len(part) >= 2 and part not in self.ascii:
                    problems.append('使わない記号: 知らない英字 ' + part)
        singles = {w for w in words if len(w) == 1}
        if any(c.swapcase() in singles for c in singles) or \
                re.search(r'(?<![A-Za-z])([A-Z][,，、]\s*[a-z]|[a-z][,，、]\s*[A-Z])(?![A-Za-z])', s):
            problems.append('使わない記号: 1字の英字の大文字と小文字が混じる')  # A, B, c
        # 「ー」はカタカナのあとだけ（ー定時間 → 一定時間）
        if re.search(r'(^|[^ァ-ヶー])ー', s):
            problems.append('使わない記号: カタカナのあとでない長音')
        # 前後がカタカナでない1字のカタカナ（方法ツ監査、0ユ9）
        if re.search(r'(^|[^ァ-ヶー・])[ァ-ヵ]($|[^ァ-ヶー・])', s):
            problems.append('使わない記号: 1字だけのカタカナ')
        # 英字・数字・「。」の読み違い（IoT → 1。T、I/O → 1/0 など）
        if re.search(r'[A-Za-z0-9][。．・][A-Za-z0-9]', s) or re.search(r'[01][IlOo]|[IlOo][01]', s):
            problems.append('使わない記号: 英数字の読み違い')
        toks = list(self.tagger(s))
        for a, b in zip(toks, toks[1:]):
            # 名詞のすぐあとの「ば」（ものばどれか → ものはどれか）
            if b.surface == 'ば' and a.feature.pos1 == '名詞':
                problems.append('使わない記号: 名詞のあとの「ば」')
            # 文の途中の「。」が名詞のすぐあと（人員配置。評価 → 人員配置・評価）
            if a.surface == '。' and b.surface != '。' and toks.index(a) > 0 and \
                    toks[toks.index(a) - 1].feature.pos1 == '名詞':
                problems.append('使わない記号: 名詞のあとの文中の「。」')
            # 「…するし書込み」: 接続助詞の「し」のすぐあとに、区切りなしで言葉
            if a.surface == 'し' and a.feature.pos2 == '接続助詞' and b.feature.pos1 != '補助記号':
                problems.append('使わない記号: 「し」のあとに区切りがない')
            # 「かかわらす」: 動詞のあとの古い「す」（かかわらず の濁点が落ちた）
            if b.surface == 'す' and b.feature.pos1 == '助動詞' and a.feature.pos1 == '動詞':
                problems.append('使わない記号: 動詞のあとの「す」')
            # 「同し部分」: 1字の名詞のあとの「し」（同じ の濁点が落ちた）
            if b.surface == 'し' and b.feature.pos1 == '動詞' and a.feature.pos1 == '名詞' and len(a.surface) == 1:
                problems.append('使わない記号: 1字の名詞のあとの「し」')
        for w in toks:
            if w.is_unk and not re.fullmatch(r'[A-Za-z0-9.]+|[ァ-ヶー]+|[,.\-"“”〇:;/]+', w.surface):
                problems.append('未知語: ' + w.surface)
            # 1字だけのひらがな・カタカナが漢字の間に浮いているのは読み違いのことが多い
        # 形の似た漢字（間い合わせ → 問い合わせ）: 似た字に変えると、まわりがより少ない言葉にまとまるなら読み違いかも
        for i, c in enumerate(s):
            if c in KANJI_ALT:
                a0, b0 = max(0, i - 6), min(len(s), i + 7)
                base = len(self.tagger(s[a0:b0]))
                for alt in KANJI_ALT[c]:
                    if len(self.tagger(s[a0:i] + alt + s[i + 1:b0])) < base:
                        problems.append(f'まぎらわしい漢字: {c} → {alt}')
                        break
        # 式の中の ＋ − が 十 一 に読まれた（応答時間十回線伝送時間一端末処理時間）
        if re.search(r'[=＝]', s):
            if re.search(r'(?<=[一-鿿])[十一](?=[一-鿿])', re.sub(r'[一二三四五六七八九十百千万数第同統単唯均画随逐不]+[十一]', '', s)):
                problems.append('まぎらわしい漢字: 式の中の 十 / 一')
        elif re.search(r'(?<=[^一二三四五六七八九十百千万数第不\d])十(?=[一-鿿])', s) and re.search(r'(?<=[一-鿿])十', s):
            problems.append('まぎらわしい漢字: 十（＋ の読み違い？）')
        return s, problems


# ---------------------------------------------------------------- ページの文字


class Word:
    __slots__ = ('t', 'x', 'y', 'w', 'h')

    def __init__(self, d, k=1.0):
        self.t = d['t']
        self.x, self.y, self.w, self.h = d['x'] * k, d['y'] * k, d['w'] * k, d['h'] * k

    @property
    def x2(self):
        return self.x + self.w

    @property
    def y2(self):
        return self.y + self.h

    @property
    def yc(self):
        return self.y + self.h / 2


_NARROW = set("Iil|!.,:;'()[]{}jft")


def width_problem(w, unit):
    """字の数に対して、箱の幅がおかしい（ほかの字がまとめて1字に読まれた・字が抜けた）"""
    t = w.t
    if all(ord(c) < 128 for c in t):
        exp = 0.0
        for c in t:
            if c in _NARROW:
                exp += 0.3
            elif c in 'mwMW':
                exp += 0.95
            elif c.isupper():
                exp += 0.68
            elif c.islower():
                exp += 0.5
            elif c.isdigit():
                exp += 0.52
            else:
                exp += 0.7
        r = w.w / (exp * unit)
        return r > 1.7 or (r < 0.4 and exp >= 1)
    if len(t) == 1:
        if t in 'ー・，。、．,.〔〕（）「」『』“”［］' or t in SMALL:
            return False
        r = w.w / unit
        return r > 1.3 or r < 0.45
    r = w.w / (len(t) * unit)
    return r > 1.35 or r < 0.5


def ascii_like(t):
    return all(ord(c) < 128 for c in t)


def seg_text(words):
    out = ''
    prev = None
    for w in words:
        if prev is not None and ascii_like(prev.t[-1]) and ascii_like(w.t[0]) and w.x - prev.x2 > 0.25 * max(w.h, prev.h):
            out += ' '
        out += w.t
        prev = w
    return out


class Row:
    def __init__(self, words, unit):
        self.words = sorted(words, key=lambda w: w.x)
        self.y = min(w.y for w in words)
        self.y2 = max(w.y2 for w in words)
        self.x = self.words[0].x
        self.x2 = max(w.x2 for w in words)
        # 大きなすき間で区切る
        self.segs = [[self.words[0]]]
        for w in self.words[1:]:
            if w.x - self.segs[-1][-1].x2 > 1.2 * unit:
                self.segs.append([w])
            else:
                self.segs[-1].append(w)
        # 「ア」「イ」などのあとに少しすき間があれば、そこで分ける（古い試験は間がせまい）
        out = []
        for sg in self.segs:
            if len(sg) > 1 and len(sg[0].t) == 1 and sg[0].t in LABEL_CHARS and sg[1].x - sg[0].x2 > 0.6 * unit:
                out += [[sg[0]], sg[1:]]
            else:
                out.append(sg)
        self.segs = out

    def text(self):
        return seg_text(self.words)


def make_rows(words, unit):
    rows = []
    big = [w for w in words if w.h >= 0.6 * unit]
    small = [w for w in words if w.h < 0.6 * unit]
    for w in sorted(big, key=lambda w: w.yc):
        for r in rows:
            if abs(r['yc'] - w.yc) < 0.45 * unit:
                r['w'].append(w)
                r['y'] = min(r['y'], w.y)
                r['y2'] = max(r['y2'], w.y2)
                break
        else:
            rows.append({'yc': w.yc, 'w': [w], 'y': w.y, 'y2': w.y2})
    # 「，」「。」など小さい字は、上下の範囲に入る行にくっつける
    for w in small:
        best = None
        for r in rows:
            if r['y'] - 0.1 * unit <= w.yc <= r['y2'] + 0.2 * unit:
                d = abs(r['yc'] - w.yc)
                if best is None or d < best[0]:
                    best = (d, r)
        if best:
            best[1]['w'].append(w)
        else:
            rows.append({'yc': w.yc, 'w': [w], 'y': w.y, 'y2': w.y2})
    # 上下が半分以上重なっている行は同じ行（「問」だけ少し下にずれて読まれることがある）
    rows.sort(key=lambda r: r['y'])
    merged = []
    for r in rows:
        if merged:
            m = merged[-1]
            ov = min(m['y2'], r['y2']) - max(m['y'], r['y'])
            if ov > 0.5 * min(m['y2'] - m['y'], r['y2'] - r['y']):
                m['w'] += r['w']
                m['y'], m['y2'] = min(m['y'], r['y']), max(m['y2'], r['y2'])
                continue
        merged.append(r)
    rows = merged
    out = [Row(r['w'], unit) for r in rows]
    out.sort(key=lambda r: r.y)
    return out


class Page:
    def __init__(self, lines, img_path, scale_to_a):
        self.img = np.array(Image.open(img_path).convert('L'))
        self.ink = self.img < 140
        self.H, self.W = self.ink.shape
        words = [Word(w) for line in lines for w in line['words']]
        hs = sorted(w.h for w in words if re.match(r'[぀-鿿]', w.t)) or [self.W / 55]
        self.unit = hs[len(hs) // 2]
        # 上下のページ番号などを外す
        words = [w for w in words if self.H * 0.04 < w.yc < self.H * 0.925]
        self.rows = make_rows(words, self.unit) if words else []
        long_rows = sorted(r.x2 for r in self.rows if len(r.words) >= 15)
        self.col_r = long_rows[len(long_rows) // 2] if long_rows else self.W * 0.9
        # ページの外側 6% は画像に入れない（「午前」の見出しのつまみがある。本文は 12〜90% のあたり）
        self.x_lo = int(self.W * 0.06)
        self.x_hi = int(self.W * 0.94)
        self.covered = np.zeros_like(self.ink)
        pad = int(self.unit * 0.12)
        for w in words:
            self.covered[max(0, int(w.y) - pad):int(w.y2) + pad, max(0, int(w.x) - pad):int(w.x2) + pad] = True

    def leftover_ink(self, x0, y0, x1, y1):
        """文字として読まれなかった黒い点の数（小さいごみは除く）"""
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.W, int(x1)), min(self.H, int(y1))
        if x1 <= x0 or y1 <= y0:
            return 0
        m = self.ink[y0:y1, x0:x1] & ~self.covered[y0:y1, x0:x1]
        if m.sum() == 0:
            return 0
        # 1〜2 ピクセルのごみを無視するため、縦横に続く点だけ数える
        core = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
        return int(core.sum())

    def ruby_above(self, x0, x1, row):
        """行のすぐ上に、文字として読まれなかった小さな字（ふりがな）があるか。
        IPA は むずかしい漢字（梱包 など）にだけ ふりがなをつける。そういう字は読み違えやすい（梱 → 朝）"""
        u = self.unit
        return self.leftover_ink(x0, row.y - 0.65 * u, x1, row.y - 0.12 * u) > 15

    def content_box(self, y0, y1):
        """画像に入る範囲（ページの外側 6% は除く。crop_band と同じ）"""
        box = content_box(self.ink[:, self.x_lo:self.x_hi], y0, y1, self.unit)
        return None if box is None else (box[0] + self.x_lo, box[1], box[2] + self.x_lo, box[3])

    def below(self, y):
        """y より下で、次の行（次の問題の「問n」など）の少し上。行がなければ本文の下はし"""
        nxt = [r.y for r in self.rows if r.y > y + self.unit * 0.3]
        return (min(nxt) - self.unit * 0.3) if nxt else self.H * 0.925

    def widest_blank(self, top, bottom):
        """top〜bottom の間で、本文の幅にまったく黒い点のない行が続くところのうち、いちばん長いところのまん中"""
        band = self.ink[int(top):int(bottom), self.x_lo:self.x_hi].sum(1)
        best, run_start = None, None
        for i, v in enumerate(list(band) + [1]):
            if v == 0 and run_start is None:
                run_start = i
            elif v != 0 and run_start is not None:
                if best is None or i - run_start > best[1] - best[0]:
                    best = (run_start, i)
                run_start = None
        return int(top) + (best[0] + best[1]) // 2 if best else None


def ink_span(profile, gap, min_ink=40):
    """profile（行または列ごとの黒い点の数）で、黒い部分の始まりと終わり。
    すき間（gap 以上の白）で分けたかたまりのうち、はしにある小さなもの（スキャンのごみ）は数えない"""
    idx = np.where(profile > 0)[0]
    if len(idx) == 0:
        return None
    groups = [[idx[0], idx[0]]]
    for i in idx[1:]:
        if i - groups[-1][1] > gap:
            groups.append([i, i])
        else:
            groups[-1][1] = i
    weight = [int(profile[a:b + 1].sum()) for a, b in groups]
    while len(groups) > 1 and weight[0] < min_ink:
        groups.pop(0); weight.pop(0)
    while len(groups) > 1 and weight[-1] < min_ink:
        groups.pop(); weight.pop()
    return groups[0][0], groups[-1][1]


def content_box(ink, y0, y1, unit=40):
    """y0〜y1 の帯の中で、黒い点がある範囲 (x0, y0, x1, y1)。はなれた小さなごみは入れない"""
    y0, y1 = max(0, int(y0)), min(ink.shape[0], int(y1))
    band = ink[y0:y1]
    gap = max(3, int(unit * 0.5))
    rs = ink_span(band.sum(1), gap)
    if rs is None:
        return None
    band = band[rs[0]:rs[1] + 1]
    cs = ink_span(band.sum(0), gap)
    return (cs[0], y0 + rs[0], cs[1] + 1, y0 + rs[1] + 1)


# ---------------------------------------------------------------- 問題に分ける


def is_label(seg):
    return len(seg) == 1 and seg[0].t in LABEL_CHARS


def label_of(seg):
    return 'エ' if seg[0].t in ('工', 'ェ') else seg[0].t


NOTICE = re.compile(r'問\s*\d+\s*から')


def header_len(row, n):
    """行が「問n」で始まるなら、「問n」の字が入っている単語の数（そうでなければ 0）"""
    want = f'問{n}'
    txt = ''
    for i, w in enumerate(row.words[:4]):
        txt += w.t
        if txt == want:
            return i + 1
        if txt.startswith(want) and i == 0:
            return 0  # 1語に「問4」と続きの字がくっついていると、どこまでが番号かわからない
        if not want.startswith(txt):
            return 0
    return 0


HEAD_CHARS = '問間門'  # 「問」は「間」「門」と読み間違えられることがある


def find_starts(pages):
    """([(番号, ページ番号, 行の番号)], 入れない番号)。番号をまちがえるくらいなら、その問題は入れない。

    1. 左はしにあって「問」（または読み間違いの「間」「門」）で始まる行、または
       「Å14」のように番号だけの行を、問題の始まりの候補にする。
    2. 番号がきちんと読めて、上から順に増えている候補を「確かな番号」にする。
    3. 確かな番号 a と b の間に、番号の読めない候補がちょうど b-a-1 個あれば、順に番号をつける。
    4. 問1 の始まりが読めないときは、「問1から…」の注意書きのすぐ下の行を問1 とする。
    5. それでも見つからない番号があれば、その1つ前の問題も入れない（2問が1つの画像に入るのを防ぐ）。
    """
    cands = []  # (ページ, 行, 読めた番号 or None)
    notice1 = None
    for pi, pg in enumerate(pages):
        for ri, r in enumerate(pg.rows):
            txt = r.text()
            if NOTICE.match(txt):
                if notice1 is None and re.match(r'問\s*1\s*から', txt):
                    notice1 = (pi, ri)
                continue
            if r.x > pg.W * 0.135 or len(r.words) < 2:
                continue
            t0 = r.words[0].t
            if not (t0 in HEAD_CHARS or t0[:1] in HEAD_CHARS and t0[1:].isdigit()
                    or re.fullmatch(r'\D?\d{1,2}', t0)):
                continue
            if re.fullmatch(r'\d{1,2}', t0) and r.words[1].t[:1] in '.,，．、':
                continue  # 裏表紙の注意事項の「11. 答案用紙は…」
            num = None
            for c in range(1, 81):
                if header_len(r, c):
                    num = c
                    break
            if num is None:
                head = ''.join(w.t for w in r.words[:3])
                m = re.match(r'^[問間門]?(\d{1,2})(?!\d)', head) or re.match(r'^\D(\d{1,2})(?!\d)', head)
                if m:
                    num = int(m.group(1))
            if num is not None and not 1 <= num <= 80:
                num = None
            cands.append((pi, ri, num))
    # 2. 確かな番号: 読めた番号のうち、上から順に増える一番長い並び
    nums = [(i, c[2]) for i, c in enumerate(cands) if c[2] is not None]
    best = []  # best[k] = 長さ k+1 の並びの最後（番号が一番小さいもの）
    prev_of = {}
    for i, n in nums:
        lo, hi = 0, len(best)
        while lo < hi:
            mid = (lo + hi) // 2
            if cands[best[mid]][2] < n:
                lo = mid + 1
            else:
                hi = mid
        prev_of[i] = best[lo - 1] if lo > 0 else None
        if lo == len(best):
            best.append(i)
        else:
            best[lo] = i
    anchors = []
    k = best[-1] if best else None
    while k is not None:
        anchors.append(k)
        k = prev_of[k]
    anchors.reverse()
    num_at = {i: cands[i][2] for i in anchors}
    # 3. 確かな番号の間をうめる（初めと終わりは 0 番と 81 番があると考える）
    bounds = [(-1, 0)] + [(i, num_at[i]) for i in anchors] + [(len(cands), 81)]
    for (ia, na), (ib, nb) in zip(bounds, bounds[1:]):
        between = [i for i in range(ia + 1, ib)]
        if len(between) == nb - na - 1:
            for k, i in enumerate(between):
                num_at[i] = na + 1 + k
    starts = sorted((n, cands[i][0], cands[i][1]) for i, n in num_at.items())
    # 4. 問1
    found = {n for n, _, _ in starts}
    if 1 not in found and notice1 is not None:
        pi, ri = notice1
        if ri + 1 < len(pages[pi].rows) and (not starts or (pi, ri + 1) < (starts[0][1], starts[0][2])):
            starts.insert(0, (1, pi, ri + 1))
            found.add(1)
    # 5. 見つからない番号の1つ前も入れない（その問題の範囲に、見つからない問題が入ってしまうため）
    drop = {n - 1 for n in range(1, 81) if n not in found}
    return starts, drop


def split_questions(pages):
    """[(番号, [(ページ番号, 行の番号の範囲), ...]), ...]"""
    starts, drop = find_starts(pages)
    qs = []
    for k, (n, pi, ri) in enumerate(starts):
        nxt = starts[k + 1] if k + 1 < len(starts) else None
        parts = []
        p, r = pi, ri
        while True:
            pg = pages[p]
            end = nxt[2] if nxt and nxt[1] == p else len(pg.rows)
            parts.append((p, r, end))
            if nxt and nxt[1] == p:
                break
            # 次のページに続くのは、ア〜エがまだそろっていないときだけ
            labels = [label_of(s) for (pp, a, b) in parts for row in pages[pp].rows[a:b] for s in row.segs if is_label(s)]
            if all(l in labels for l in LABELS) or p + 1 >= len(pages) or (nxt and nxt[1] < p + 1):
                break
            p, r = p + 1, 0
            if nxt and nxt[1] == p and nxt[2] == 0:
                break
        if n not in drop:
            qs.append((n, parts))
    return qs


# ---------------------------------------------------------------- 1問を組み立てる


class Built:
    """1問分の読み取り結果（A・B 両方で作って比べる）"""

    def __init__(self):
        self.stem_rows = []      # [(page, row, kind)] kind = body / fig
        self.stem_texts = []     # 本文の段落（直したあと）
        self.stem_problems = []
        self.choices = None      # [文] または None
        self.choice_problems = []
        self.choice_rows = []    # [(page, row)]
        self.problems = []
        self.par_group = []      # 段落ごとの、本文のかたまりの番号


def build(pages, parts, checker, n):
    b = Built()
    b.number = n
    rows = [(p, pages[p].rows[i]) for (p, a, e) in parts for i in range(a, e)]
    if not rows:
        b.problems.append('行がない')
        return b
    # ア〜エ の位置
    labels = []
    for k, (p, r) in enumerate(rows):
        for si, s in enumerate(r.segs):
            if is_label(s) and (si + 1 < len(r.segs) or si == 0 or True):
                labels.append((k, si, label_of(s)))
    seq = None
    for i in range(len(labels)):
        if labels[i][2] == 'ア' and [l[2] for l in labels[i:i + 4]] == list(LABELS):
            seq = labels[i:i + 4]
            if len(labels) == i + 4:
                break
    if seq is None:
        b.problems.append('ア〜エが見つからない')
        b.stem_rows = [(p, r, 'fig', None) for p, r in rows]
        return b
    if len(labels) > labels.index(seq[0]) + 4:
        b.problems.append('ア〜エの後にも記号がある')
    first_choice = seq[0][0]
    # ---- 問題文
    p0, r0 = rows[0]
    unit = pages[p0].unit
    head = r0.segs[0]
    # 「問1」のあとの最初の字の位置が本文の左端
    hw = [w for w in r0.words]
    idx = header_len(r0, n) - 1
    if idx < 0 or idx + 1 >= len(hw):
        b.problems.append('問題文の始まりが読めない')
        b.stem_rows = [(p, r, 'fig', None) for p, r in rows[:first_choice]]
        col_l = r0.x + unit * 2
    else:
        col_l = None
    stem_ok = True
    paragraphs = []
    group = -1
    for k in range(first_choice):
        p, r = rows[k]
        pg = pages[p]
        if k == 0:
            words = hw[idx + 1:]
            if not words:
                continue
            body = len(Row(words, pg.unit).segs) == 1
            if col_l is None:
                # 2行目の左端（あれば）を本文の左端にする
                col_l = rows[1][1].x if first_choice > 1 and abs(rows[1][1].x - words[0].x) < 2 * unit else words[0].x
            if body:
                group += 1
                b.stem_rows.append((p, r, 'body', group))
                paragraphs.append([words])
                b.par_group.append(group)
                if pg.leftover_ink(words[0].x - 0.2 * unit, r.y - 0.1 * unit, pg.W * 0.95, r.y2 + 0.1 * unit) > 15:
                    b.stem_problems.append(f'読めない部分: {r.text()[:15]}')
                if pg.ruby_above(words[0].x, words[-1].x2, r):
                    b.stem_problems.append(f'ふりがな（むずかしい漢字）: {r.text()[:15]}')
                b.stem_problems += [f'字の幅: {w.t}' for w in words if width_problem(w, unit)]
            else:
                b.stem_rows.append((p, r, 'fig', None))
                stem_ok = False
                b.stem_problems.append('1行目に図や式がある')
            continue
        body = len(r.segs) == 1 and -0.6 * unit < r.x - col_l < 1.6 * unit and \
            any(re.match(r'[぀-鿿]', w.t) for w in r.words)
        if body:
            prev_kind = b.stem_rows[-1][2] if b.stem_rows else 'fig'
            prev_row = b.stem_rows[-1][1] if b.stem_rows else None
            new_par = prev_kind != 'body' or r.x - col_l > 0.6 * unit or \
                (prev_row is not None and prev_row.x2 < pg.col_r - 1.5 * unit) or \
                bool(re.match(r'[（(]\s*\d', r.text()))
            if prev_kind != 'body':
                group += 1
            if new_par:
                paragraphs.append([r.words])
                b.par_group.append(group)
            else:
                paragraphs[-1].append(r.words)
            b.stem_rows.append((p, r, 'body', group))
            if pg.leftover_ink(col_l - 1.5 * unit, r.y - 0.1 * unit, pg.W * 0.95, r.y2 + 0.1 * unit) > 15:
                b.stem_problems.append(f'読めない部分: {r.text()[:15]}')
            if pg.ruby_above(r.words[0].x, r.words[-1].x2, r):
                b.stem_problems.append(f'ふりがな（むずかしい漢字）: {r.text()[:15]}')
            b.stem_problems += [f'字の幅: {w.t}' for w in r.words if width_problem(w, unit)]
        else:
            b.stem_rows.append((p, r, 'fig', None))
    for par in paragraphs:
        raw = ''.join(seg_text(ws) for ws in par)
        fixed, probs = checker.fix(raw)
        b.stem_texts.append(fixed)
        b.stem_problems += probs
    if not paragraphs:
        b.stem_problems.append('問題文がない')
    elif not re.search(r'[。？?：:）)」〕]$', b.stem_texts[-1]):
        b.stem_problems.append('問題文の終わりが「。」でない')  # 「…どれ」で切れている
    # ---- 選択肢
    choice_rows = rows[first_choice:]
    b.choice_rows = [(p, r) for p, r in choice_rows]
    # ラベルの位置から、それぞれの選択肢の範囲を決める
    lab_pos = []
    for (k, si, l) in seq:
        p, r = rows[k]
        w = r.segs[si][0]
        lab_pos.append((k, p, w))
    texts = []
    cprob = []
    for i, (k, p, lw) in enumerate(lab_pos):
        pg = pages[p]
        # 同じ行の右にある次のラベル
        right = pg.W * 0.95
        for (k2, p2, w2) in lab_pos:
            if k2 == k and w2.x > lw.x:
                right = min(right, w2.x - 0.3 * unit)
        # 下の範囲: 次のラベルの行（同じ列）まで
        end_k = len(rows)
        for (k2, p2, w2) in lab_pos:
            if k2 > k:
                end_k = min(end_k, k2)
        words_rows = []
        for kk in range(k, end_k):
            pp, rr = rows[kk]
            if pp != p:
                cprob.append('選択肢がページをまたぐ')
                break
            ws = [w for w in rr.words if w is not lw and lw.x2 - 0.1 * unit < w.x and w.x2 < right + 0.3 * unit]
            others = [w for w in rr.words if w is not lw and w not in ws and not (lw.x - 0.5 * unit < w.x < lw.x2 + 0.5 * unit)]
            if kk > k and any(w.x < lw.x2 for w in others):
                cprob.append('選択肢の左に何かある')
            if ws:
                words_rows.append((rr, ws))
        if not words_rows:
            cprob.append('選択肢が空（図）')
            texts.append('')
            continue
        segs = sum(len(Row(ws, unit).segs) for _, ws in words_rows)
        if segs != len(words_rows):
            cprob.append('選択肢の中にすき間（表・式）')
        x_text = min(ws[0].x for _, ws in words_rows)
        for rr, ws in words_rows:
            if pg.leftover_ink(lw.x2 + 0.15 * unit, rr.y - 0.1 * unit, right, rr.y2 + 0.1 * unit) > 15:
                cprob.append('選択肢に読めない部分')
            if pg.ruby_above(ws[0].x, ws[-1].x2, rr):
                cprob.append('選択肢にふりがな（むずかしい漢字）')
            cprob += [f'字の幅: {w.t}' for w in ws if width_problem(w, unit)]
        # 選択肢の範囲（ラベルの行から次まで）の、行のすき間にも読めない黒（図）がないか
        y_top = words_rows[0][0].y
        y_bot = words_rows[-1][0].y2
        if pg.leftover_ink(lw.x2 + 0.15 * unit, y_top, right, y_bot) > 15:
            cprob.append('選択肢に図がある')
        raw = ''.join(seg_text(ws) for _, ws in words_rows)
        fixed, probs = checker.fix(raw)
        cprob += probs
        texts.append(fixed)
    b.choices = texts
    b.choice_problems = sorted(set(cprob))
    if not stem_ok and not b.stem_problems:
        b.stem_problems.append('図')
    return b


# ---------------------------------------------------------------- 画像の切り出し


def crop_band(pages, segs, path, blank=()):
    """segs = [(page, y0, y1)] を縦につないで 200dpi の画像にする。
    blank = [(page, x0, y0, x1, y1)] は白くぬる（画像の中の「問n」。アプリが上に問題番号を出すので）"""
    ims = []
    for p, y0, y1 in segs:
        pg = pages[p]
        img, ink = pg.img, pg.ink.copy()
        ink[:, :pg.x_lo] = False
        ink[:, pg.x_hi:] = False
        mine = [b for b in blank if b[0] == p]
        if mine:
            img = img.copy()
            for _, bx0, by0_, bx1, by1_ in mine:
                img[int(by0_):int(by1_), int(bx0):int(bx1)] = 255
                ink[int(by0_):int(by1_), int(bx0):int(bx1)] = False
        box = content_box(ink, y0, y1, pg.unit)
        if box is None:
            continue
        x0, by0, x1, by1 = box
        pad = int(pg.unit * 0.3)
        im = img[max(0, by0 - pad):by1 + pad, max(0, x0 - pad):x1 + pad]
        ims.append(im)
    if not ims:
        return False
    k = OUT_DPI / 72 * pages[0].pdf_w / pages[0].W
    w = max(im.shape[1] for im in ims)
    canvas = np.full((sum(im.shape[0] for im in ims), w), 255, np.uint8)
    y = 0
    for im in ims:
        canvas[y:y + im.shape[0], :im.shape[1]] = im
        y += im.shape[0]
    pil = Image.fromarray(canvas)
    pil = pil.resize((max(1, int(pil.width * k)), max(1, int(pil.height * k))), Image.LANCZOS)
    # 白黒のスキャンなので 4 階調で十分（ファイルが 1/4 くらいになる）
    pil = pil.point(lambda v: (v // 64) * 85).quantize(colors=4, dither=Image.Dither.NONE)
    pil = trim_edge_specks(pil)
    pil.save(path, optimize=True)
    return True


def trim_edge_specks(pil):
    """画像の上・下のはしにある、はなれた細いすじ（スキャンの点・次の行のふりがな）を切りとる。
    200dpi の画像で、高さ 18 点以下・ほかの部分から 20 点以上はなれていて、ほかに字の高さ（25 点以上）のものがあるとき"""
    ink = np.array(pil.convert('L')) < 128
    rows = np.where(ink.sum(1) > 0)[0]
    if len(rows) == 0:
        return pil
    groups = [[rows[0], rows[0]]]
    for r in rows[1:]:
        if r - groups[-1][1] > 12:
            groups.append([r, r])
        else:
            groups[-1][1] = r
    margin = int(rows[0])  # 上の白い部分と同じだけ、下にも白を残す
    top, bottom = 0, pil.height
    while len(groups) >= 2 and max(b - a + 1 for a, b in groups) >= 25:
        g, nb = groups[-1], groups[-2]
        if g[1] - g[0] + 1 <= 18 and g[0] - nb[1] >= 20:
            groups.pop()
            bottom = min(pil.height, int(nb[1]) + 1 + margin)
            continue
        g, nb = groups[0], groups[1]
        if g[1] - g[0] + 1 <= 18 and nb[0] - g[1] >= 20:
            groups.pop(0)
            top = max(0, int(nb[0]) - margin)
            continue
        break
    return pil if (top, bottom) == (0, pil.height) else pil.crop((0, top, pil.width, bottom))


def rows_band(pages, items, unit_gap=0.35):
    """[(page, row)] の上から下までの範囲（ページごと）"""
    by_page = {}
    for p, r in items:
        lo, hi = by_page.get(p, (1e9, -1e9))
        by_page[p] = (min(lo, r.y), max(hi, r.y2))
    return [(p, lo - pages[p].unit * unit_gap, hi + pages[p].unit * unit_gap) for p, (lo, hi) in sorted(by_page.items())]


def choice_cut(pages, a):
    """問題文の画像と選択肢の画像の境目 (y, きれいに切れるか)。「ア」の行の上 3 行ぶんの中で、
    いちばん長くまっ白なところのまん中（分数などは「ア」の行より上にはみ出すので、行の位置だけで切ると字が切れる）。
    白い行がなければ（選択肢が表の行のとき）、「ア」のすぐ上の表の横線の下で切り、きれいでないとする"""
    cp, cr = a.choice_rows[0]
    pg = pages[cp]
    first = min(r.y for p, r, *_ in a.stem_rows if p == cp) if any(p == cp for p, *_ in a.stem_rows) else 0
    top = int(max(first, cr.y - 3 * pg.unit))
    y = pg.widest_blank(top, cr.y)
    if y is not None:
        return y, True
    lo = int(cr.y - 0.8 * pg.unit)
    band = pg.ink[lo:int(cr.y), pg.x_lo:pg.x_hi].sum(1)
    line = lo + int(np.argmax(band)) if len(band) else int(cr.y - pg.unit * 0.25)
    return line + 3, False


def header_blank(pages, a):
    """問題の最初の行の「問n」の字の場所（「問n」と読めたときだけ。右はしは選択肢の「ア」の少し右まで）"""
    p0, r0 = a.stem_rows[0][0], a.stem_rows[0][1]
    col = a.choice_rows[0][1].x
    u = pages[p0].unit
    hl = header_len(r0, a.number)
    ws = r0.words[:hl]
    if not ws or ws[0].x > pages[p0].W * 0.135 or max(w.x2 for w in ws) > col + 0.6 * u:
        return ()
    pad = 0.15 * u
    return [(p0, min(w.x for w in ws) - pad, min(w.y for w in ws) - pad,
             max(w.x2 for w in ws) + pad, max(w.y2 for w in ws) + pad)]


def between(pages, prev_row, next_row, p_prev, p_next, extra_bottom=None):
    """前の本文の行と次の本文の行の間（図の場所）"""
    out = []
    if p_prev == p_next:
        out.append((p_prev, prev_row.y2 + pages[p_prev].unit * 0.3 if prev_row else 0,
                    next_row.y - pages[p_prev].unit * 0.3 if next_row else extra_bottom))
    return out


# ---------------------------------------------------------------- 1試験


def is_word_problem(x):
    return x.startswith(('辞書にない', '未知語', '使わない記号', 'かっこ', '字の幅', 'まぎらわしい'))


def process_exam(eid, pdf_dir, work_dir, out_dir, checker):
    title, year = exam_title(eid)
    qs_pdf = os.path.join(pdf_dir, f'{eid}_fe_am_qs.pdf')
    ans = read_answers(os.path.join(pdf_dir, f'{eid}_fe_am_ans.pdf'))
    work = os.path.join(work_dir, eid)
    os.makedirs(work, exist_ok=True)
    render_and_ocr(qs_pdf, work)
    pdf = pymupdf.open(qs_pdf)
    built = {}
    pages_by = {}
    for tag in WIDTHS:
        data = json.load(open(os.path.join(work, tag + '.json'), encoding='utf-8-sig'))
        pages = []
        for i in range(pdf.page_count):
            pg = Page(data.get(f'p{i + 1:02d}.png', []), os.path.join(work, tag, f'p{i + 1:02d}.png'), 1)
            pg.pdf_w = pdf[i].rect.width
            pages.append(pg)
        pages_by[tag] = pages
        built[tag] = {n: build(pages, parts, checker, n) for n, parts in split_questions(pages)}
    pages = pages_by['A']
    exam_id = f'{eid}_am'
    img_dir = os.path.join(out_dir, 'img')
    os.makedirs(img_dir, exist_ok=True)
    out, report = [], {}
    for n in range(1, 81):
        a = built['A'].get(n)
        bb = built['B'].get(n)
        qid = f'{exam_id}_{n:02d}'
        rep = {}
        if a is None or n not in ans:
            rep['skip'] = '問題が見つからない' if a is None else '正解がない'
            report[qid] = rep
            continue
        # ---- 問題文を文字にしてよいか
        reads = [built[t].get(n) for t in WIDTHS]
        # 問題文: A の並び（本文と図の位置）がおかしくなく、3つの読み取りのうち2つ以上が
        # すべての確認を通って同じ文になったときだけ文字にする
        stem_text_ok = False
        if not a.problems and not [x for x in a.stem_problems if not is_word_problem(x)] and a.stem_texts:
            votes = {}
            for r in reads:
                if r and not r.problems and not r.stem_problems and r.stem_texts and r.par_group == a.par_group:
                    votes[tuple(r.stem_texts)] = votes.get(tuple(r.stem_texts), 0) + 1
            win = [t for t, c in votes.items() if c >= 2]
            if win:
                a.stem_texts = list(win[0])
                stem_text_ok = True
            else:
                rep['stem_reads'] = [r.stem_texts if r else None for r in reads]
        choices_ok = False
        if not a.problems and a.choices is not None and \
                not [x for x in a.choice_problems if not is_word_problem(x)] and all(a.choices):
            votes = {}
            for r in reads:
                if r and not r.problems and r.choices and not r.choice_problems and all(r.choices):
                    votes[tuple(r.choices)] = votes.get(tuple(r.choices), 0) + 1
            win = [t for t, c in votes.items() if c >= 2]
            if win:
                a.choices = list(win[0])
                choices_ok = True
            else:
                rep['choice_reads'] = [r.choices if r else None for r in reads]
        rep['stem_problems'] = a.problems + a.stem_problems
        rep['choice_problems'] = a.choice_problems
        blocks = []
        img_no = 0

        def save(segs, blank=()):
            nonlocal img_no
            img_no += 1
            name = f'{qid}_{img_no}.png'
            if crop_band(pages, segs, os.path.join(img_dir, name), blank):
                return name
            img_no -= 1
            return None

        all_rows = [(p, r) for p, r, *_ in a.stem_rows] + a.choice_rows
        whole = False  # 問題全体を1枚の画像にしたか
        if a.choices is None:
            # ア〜エ が見つからない → 問題全体を1枚の画像に
            segs = rows_band(pages, all_rows)
            segs[-1] = (segs[-1][0], segs[-1][1], pages[segs[-1][0]].below(segs[-1][2]))
            name = save(segs)
            blocks.append({'type': 'image', 'src': name})
            stem_text_ok = choices_ok = False
        elif stem_text_ok:
            # 本文は文字、本文の行の間にある図は画像（上からの順）
            items = a.stem_rows
            k = 0
            while k < len(items):
                j = k
                kind = items[k][2]
                while j + 1 < len(items) and items[j + 1][2] == kind:
                    j += 1
                if kind == 'body':
                    g = items[k][3]
                    blocks.append({'type': 'text', 'text': '\n'.join(
                        t for t, gi in zip(a.stem_texts, a.par_group) if gi == g)})
                else:
                    if j == len(items) - 1 and not choices_ok:
                        break  # 最後の図は選択肢の画像に入れる
                    figs = items[k:j + 1]
                    prev = items[k - 1] if k > 0 else None
                    nxt = items[j + 1] if j + 1 < len(items) else None
                    segs = []
                    for p in sorted({it[0] for it in figs}):
                        u = pages[p].unit
                        if prev and prev[0] == p:
                            top = prev[1].y2 + 0.25 * u
                        else:
                            top = min(it[1].y for it in figs if it[0] == p) - 0.4 * u
                        if nxt and nxt[0] == p:
                            bot = nxt[1].y - 0.25 * u
                        elif nxt is None and a.choice_rows and a.choice_rows[0][0] == p:
                            bot = a.choice_rows[0][1].y - 0.25 * u
                        else:
                            bot = pages[p].below(max(it[1].y2 for it in figs if it[0] == p))
                        segs.append((p, top, bot))
                    # 字1つより小さい図（スキャンのごみ・はぐれたふりがな）は入れない
                    boxes = [pages[p].content_box(t, bt) for p, t, bt in segs]
                    boxes = [(bx, p) for bx, p in zip(boxes, [sg[0] for sg in segs]) if bx]
                    tiny = all(bx[3] - bx[1] < 0.9 * pages[p].unit and bx[2] - bx[0] < 2.5 * pages[p].unit
                               for bx, p in boxes)
                    name = None if tiny else save(segs)
                    if name:
                        blocks.append({'type': 'image', 'src': name})
                k = j + 1
        if not stem_text_ok and a.choices is not None:
            # 問題文は画像（選択肢が画像なら、選択肢の前の図もいっしょに選択肢の画像に入る）
            stem_items = [(p, r) for p, r, *_ in a.stem_rows]
            segs = rows_band(pages, stem_items)
            cp, cr = a.choice_rows[0]
            cut, clean = choice_cut(pages, a)
            if not clean and not choices_ok:
                # 選択肢が表の行で、問題文との間に白い行がない → 表を切らないように、問題全体を1枚に
                segs = rows_band(pages, all_rows)
                segs[-1] = (segs[-1][0], segs[-1][1], pages[segs[-1][0]].below(segs[-1][2]))
                whole = True
            else:
                # 図の下のほう（字のない部分）が切れないように、選択肢のすぐ上・ページの本文の下はしまで
                segs = [(p, y0, cut if p == cp else pages[p].below(y1)) for p, y0, y1 in segs]
            name = save(segs, header_blank(pages, a))
            blocks = [{'type': 'image', 'src': name}]
        choices_image = None
        choices = a.choices if choices_ok else ['', '', '', '']
        if a.choices is not None and not choices_ok and not whole:
            # 選択肢の画像: 最後の本文の行の下から問題の終わりまで
            if stem_text_ok:
                last_body = [(p, r) for p, r, kind, _ in a.stem_rows if kind == 'body'][-1]
                start_p, start_y = last_body[0], last_body[1].y2 + pages[last_body[0]].unit * 0.25
            else:
                start_p, start_y = a.choice_rows[0][0], choice_cut(pages, a)[0]
            segs = []
            bands = rows_band(pages, a.choice_rows)
            bands[-1] = (bands[-1][0], bands[-1][1], pages[bands[-1][0]].below(bands[-1][2]))
            for p, y0, y1 in bands:
                if p == start_p:
                    y0 = start_y
                segs.append((p, y0, y1))
            choices_image = save(segs)
        qtext = '\n'.join(b['text'] for b in blocks if b.get('type') == 'text')
        out.append({
            'id': qid, 'exam': exam_id, 'year': year, 'subject': '科目A', 'number': n,
            'question': qtext, 'blocks': blocks, 'choices': choices, 'choicesImage': choices_image,
            'answerIndex': ans[n],
            'source': f'出典：{title} 基本情報技術者試験 午前 問{n}',
            'category': '', 'topic': '', 'explanation': '',
        })
        rep['stem'] = 'text' if stem_text_ok else 'image'
        rep['choices'] = 'text' if choices_ok else ('image' if choices_image else 'none')
        report[qid] = rep
    with open(os.path.join(out_dir, exam_id + '.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(work_dir, f'report_{eid}.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    st = sum(1 for r in report.values() if r.get('stem') == 'text')
    ch = sum(1 for r in report.values() if r.get('choices') == 'text')
    both = sum(1 for r in report.values() if r.get('stem') == 'text' and r.get('choices') == 'text')
    print(f'{eid}: {len(out)}問  問題文が文字 {st}  選択肢が文字 {ch}  全部文字 {both}  '
          f'抜け {80 - len(out)}')
    return {'id': exam_id, 'file': exam_id + '.json', 'year': year, 'subject': '科目A',
            'title': f'{title} 午前', 'count': len(out)}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    pdf_dir, work_dir, out_dir = args[:3]
    ids = args[3:] or sorted({f[:-len('_fe_am_qs.pdf')] for f in os.listdir(pdf_dir) if f.endswith('_fe_am_qs.pdf')})
    if '--ocr-only' in sys.argv:
        for eid in ids:
            os.makedirs(os.path.join(work_dir, eid), exist_ok=True)
            render_and_ocr(os.path.join(pdf_dir, f'{eid}_fe_am_qs.pdf'), os.path.join(work_dir, eid))
            print('OCR', eid, flush=True)
        return
    checker = Checker()
    os.makedirs(out_dir, exist_ok=True)
    index = [process_exam(eid, pdf_dir, work_dir, out_dir, checker) for eid in ids]
    with open(os.path.join(out_dir, 'index_old.json'), 'w', encoding='utf-8') as f:
        json.dump({'exams': index}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
