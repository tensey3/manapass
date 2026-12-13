"""平成21〜令和元年度（2009〜2019）の基本情報 午後の過去問のうち、今の科目B に合う
問8（アルゴリズム・22回）と 問1（情報セキュリティ・2014〜2019 の 12回）を、IPA の PDF（スキャン画像）から作る。

    python tool/questions/extract_pm.py <PDFフォルダ> <作業フォルダ> <出力フォルダ> [試験ID ...]

PDF フォルダには <試験ID>_fe_pm_qs.pdf と <試験ID>_fe_pm_ans.pdf を置く。
作業フォルダには、先に OCR した結果を置く（<試験ID>/A.json・B.json・C.json と、ページの画像 A/ B/ C/、
どのページが 問1・問8 かを書いた pages.json）。

午後の問題は1問が4〜8ページあり、空欄（a, b, c …）がいくつもあって、空欄ごとに答える。
アプリは1問に答えが1つなので、空欄ごとに1問にする（ID は 2019r01a_pm08_1a = 問8 設問1 の空欄 a）。
同じ問題の空欄は、問題文（説明・プログラム・設問の文）を共有する（画像は同じファイルを使う）。

extract_old.py（午前）と同じく、読み間違いがあっても アプリに間違った文が出ないようにする。
段落ごとに、次の全部を通ったときだけ文字にし、ほかは「PDF から切り出した画像」にする。
  1. ページを3つの大きさで読み、2つ以上が同じ文になる
  2. 文字として読めなかった黒い部分（空欄の四角・式・図）が行に残っていない
  3. Checker（辞書・形態素解析・記号・まぎらわしい字）の確認を全部通る
  4. 段落の行が右はしまで続き（プログラムや表の行ではない）、「。」などで終わる
段落でない部分（図・表・プログラム・空欄のある文）は、文字の段落の間をそのまま画像にするので、抜けはない。
解答群は、空欄ごとに choicesImage（画像）にし、ア・イ・ウ… のボタンの数は 3つの読み取りで数える。
正解は IPA の解答 PDF（文字データがある）からそのまま取る。
順不同（どちらの順でも正解）や「2つ選ぶ」設問は、アプリの形（答え1つ）に合わないので入れない。

出力: <出力フォルダ>/<試験ID>_pm.json、img/ の画像、作業フォルダの report_pm_<試験ID>.json
"""
import json
import os
import re
import sys
import unicodedata

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_old as eo  # noqa: E402

TAGS = ('A', 'B', 'C')
KANA_SEQ = 'アイウエオカキクケコサシスセソタチツテト'
# ラベルの字によくある読み違い
LABEL_FIX = {'工': 'エ', 'ェ': 'エ', '才': 'オ', 'ォ': 'オ', '力': 'カ', 'ヵ': 'カ', '牛': 'キ', 'ヶ': 'ケ', '口': 'コ',
             'ィ': 'イ', 'ァ': 'ア', 'ゥ': 'ウ', '夕': 'タ'}
# 「設」は くずれて読まれることがある（三一ロ殳問3・三一設問3）
SETSUMON = re.compile(r'^[^ぁ-ん,，、。]{0,4}?[設殳][問間門]\s*(\d*)')  # 前の字は くずれた「設」のかけらだけ


# ---------------------------------------------------------------- 正解（解答 PDF の1ページ目の表）


def read_answers(path):
    """[{q, sq, blank, ans, note}]。表は左右2列。設問番号・空欄の字は、なければ前の行のもの"""
    page = pymupdf.open(path)[0]
    mid = page.rect.width / 2
    cells = {}
    for x0, y0, x1, y1, t, *_ in page.get_text('words'):
        if y0 < 100 or y0 > 780:
            continue
        cells.setdefault((0 if x0 < mid else 1, round(y0)), []).append((x0, t))
    rows, notes = [], []
    cur = {0: [None, None], 1: [None, None]}
    for (col, y), ws in sorted(cells.items()):
        s = unicodedata.normalize('NFKC', ''.join(t for _, t in sorted(ws))).replace(' ', '')
        if s == '問番号正解備考':
            continue
        m = re.fullmatch(r'(?:問(\d+))?(?:設問(\d+))?([a-zⅰ]?)([ア-ン]+|正解なし|全員正解)(.*)', s)
        if not m:
            if s:
                notes.append((col, y, s))
            continue
        q, sq, blank, ans, note = m.groups()
        if q:
            cur[col] = [int(q), None]
        if sq:
            cur[col][1] = int(sq)
        rows.append({'q': cur[col][0], 'sq': cur[col][1], 'blank': blank.replace('ⅰ', 'i') or None,
                     'ans': ans, 'note': note or None, 'col': col, 'y': y})
    for col, y, s in notes:
        near = [r for r in rows if r['col'] == col and abs(r['y'] - y) <= 10]
        if not near:
            raise ValueError(f'{path}: 備考の行が見つからない: {s}')
        for r in near:
            r['note'] = s
    return rows


# ---------------------------------------------------------------- ページ


def load_pages(work, first, last, pdf):
    """pages[tag][p] = Page（p は 1 から。first〜last だけ）"""
    out = {}
    for tag in TAGS:
        data = json.load(open(os.path.join(work, tag + '.json'), encoding='utf-8-sig'))
        out[tag] = {}
        for p in range(first, last + 1):
            pg = eo.Page(data.get(f'p{p:02d}.png', []), os.path.join(work, tag, f'p{p:02d}.png'), 1)
            pg.pdf_w = pdf[p - 1].rect.width
            out[tag][p] = pg
    return out


def thin_leftover(pg, x0, y0, x1, y1):
    """字の箱（すき間なし）の外にある、縦に 0.45 字以上続く細い線（読まれなかった かっこ「(」「)」・縦線）があるか。
    leftover_ink は細い線をごみとして数えないので、(3) が 3 と読まれても気づかない"""
    if not hasattr(pg, 'covered0'):
        pg.covered0 = pg.ink & False
        for r in pg.rows:
            for w in r.words:
                pg.covered0[int(w.y):int(w.y2) + 1, int(w.x):int(w.x2) + 1] = True
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(pg.W, int(x1)), min(pg.H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return False
    m = (pg.ink[y0:y1, x0:x1] & ~pg.covered0[y0:y1, x0:x1]).astype('int32')
    need = int(0.45 * pg.unit)
    run = m.copy()
    for i in range(1, m.shape[0]):
        run[i] = (run[i - 1] + 1) * m[i]
    return bool(run.max() >= need) if run.size else False


def ntext(row):
    return unicodedata.normalize('NFKC', row.text()).replace(' ', '')


def ink_left(pg, row):
    """行の左はしの黒い点（空欄の四角が行の頭にあっても、そこを行の始まりにする）"""
    band = pg.ink[int(row.y):int(row.y2) + 1, pg.x_lo:pg.x_hi].sum(0)
    idx = [i for i, v in enumerate(band) if v > 0]
    return pg.x_lo + idx[0] if idx else row.x


# 位置は (ページ, y)。区間は [始まり, 終わり)


def rows_in(pages, start, end):
    """start〜end の間の行 [(p, row)]（読む順）"""
    out = []
    for p in range(start[0], end[0] + 1):
        for r in pages[p].rows:
            pos = (p, r.y)
            if start <= pos < end:
                out.append((p, r))
    return out


def page_bottom(pg):
    return pg.H * 0.925


def page_top(pg):
    return pg.H * 0.04


# ---------------------------------------------------------------- 段落（文字にするか）


class Para:
    def __init__(self):
        self.rows = []  # [(p, row)]
        self.text = None
        self.problems = []


def paragraphs(pages, items):
    """本文らしい行を段落にまとめる。items = [(p, row)]"""
    out = []
    cur = None
    prev = None  # すぐ前の行
    for p, r in items:
        pg = pages[p]
        u = pg.unit
        jp = any(re.match(r'[぀-鿿]', w.t) for w in r.words) and not re.match(r'注\s*記|注\s*\d', ntext(r))
        single = len(r.segs) == 1
        x = ink_left(pg, r)
        full = r.x2 >= pg.col_r - 1.5 * u
        if cur is not None:
            lp, lr = cur.rows[-1]
            lpg = pages[lp]
            prev_full = lr.x2 >= lpg.col_r - 1.5 * lpg.unit
            same_page_near = lp == p and r.y - lr.y2 < 1.3 * u
            next_page_top = lp == p - 1 and not [rr for rr in pg.rows if rr.y < r.y]
            left = cur.left if cur.left is not None else x
            if single and jp and prev_full and (same_page_near or next_page_top) and abs(x - left) < 0.6 * u:
                cur.rows.append((p, r))
                cur.left = left
                prev = (p, r)
                continue
            out.append(cur)
            cur = None
        if single and jp:
            cur = Para()
            cur.rows = [(p, r)]
            cur.left = None
            cur.first_x = x
            cur.full_first = full
            # すぐ前の行が右はしまで続いていて「。」で終わらない → 文の途中から始まっている
            cur.cont = False
            cur.header = getattr(r, 'is_header', False)
            # すぐ上に、読まれなかった行（黒い点）がある → その行からの続きかもしれない
            if pg.leftover_ink(pg.x_lo, r.y - 1.5 * u, pg.x_hi, r.y - 0.2 * u) > 15:
                cur.cont = True
            if prev is not None:
                pp, pr = prev
                ppg = pages[pp]
                if pr.x2 >= ppg.col_r - 1.5 * ppg.unit and not re.search(r'[。：）〕]$', ntext(pr)):
                    cur.cont = True
        prev = (p, r)
        # 本文でない行（図・表・プログラム）は段落にしない
    if cur is not None:
        out.append(cur)
    return out


def region_text(pages, rows_a, tag, pages_a):
    """A の行 rows_a の範囲を、ほかの読み取り（tag）で読んだ文"""
    by_page = {}
    for p, r in rows_a:
        lo, hi = by_page.get(p, (1e9, -1e9))
        by_page[p] = (min(lo, r.y), max(hi, r.y2))
    parts = []
    for p, (lo, hi) in sorted(by_page.items()):
        pg, pa = pages[p], pages_a[p]
        s = pg.W / pa.W
        u = pa.unit
        for r in pg.rows:
            if lo - 0.3 * u <= (r.y + r.y2) / 2 / s <= hi + 0.3 * u:
                parts.append(r.text())
    return parts


def join_lines(parts):
    """行をつなぐ。英字で終わり英字で始まる（単語が行で切れたかもしれない）ときは None"""
    out = ''
    for t in parts:
        t = t.strip()
        if out and re.search(r'[A-Za-z0-9]$', out) and re.match(r'[A-Za-z0-9]', t):
            return None
        out += t
    return out


def check_para(par, P, checker):
    pa = P['A']
    probs = []
    if not par.full_first and len(par.rows) > 1:
        probs.append('1行目が右はしまで続かない')
    for k, (p, r) in enumerate(par.rows):
        pg = pa[p]
        u = pg.unit
        if k < len(par.rows) - 1 and r.x2 < pg.col_r - 1.5 * u:
            probs.append('行が右はしまで続かない')
        if pg.leftover_ink(ink_left(pg, r) - 0.3 * u, r.y - 0.1 * u, pg.W * 0.95, r.y2 + 0.1 * u) > 15:
            probs.append(f'読めない部分: {r.text()[:15]}')
        if thin_leftover(pg, ink_left(pg, r) - 0.3 * u, r.y - 0.05 * u, pg.W * 0.95, r.y2 + 0.05 * u):
            probs.append(f'読めない細い線（かっこ？）: {r.text()[:15]}')
        if pg.ruby_above(r.words[0].x, r.words[-1].x2, r):
            probs.append(f'ふりがな: {r.text()[:15]}')
        probs += [f'字の幅: {w.t}' for w in r.words if eo.width_problem(w, u)]
        # 添字（始点ₚ など）: 小さく、行の字より下にある英数字
        jc = sorted(w.yc for w in r.words if re.match(r'[぀-鿿]', w.t))
        if jc:
            mid = jc[len(jc) // 2]
            for w in r.words:
                if re.match(r'[A-Za-z0-9+\-]', w.t) and w.h < 0.8 * u and w.yc > mid + 0.25 * u:
                    probs.append(f'添字: {w.t}')
    if par.cont:
        probs.append('前の行からの続き（文の途中から始まる）')
    reads = {}
    for tag in TAGS:
        parts = [r.text() for _, r in par.rows] if tag == 'A' else region_text(P[tag], par.rows, tag, pa)
        raw = join_lines(parts)
        if raw is None:
            reads[tag] = (None, ['英字が行で切れている'])
            continue
        if re.search(r'[①-⑳⑴-⒇❶-❿]', raw):
            # 「(4)」が「④」と読まれることがある（④ も IPA で使う字なので、どちらか決められない）
            reads[tag] = (None, ['丸数字（かっこ数字の読み違いかもしれない）'])
            continue
        if par.header:
            raw = re.sub(r'^[問間門]\s*\d{1,2}(?!\d)\s*', '', raw)
        raw = re.sub(r'\s*[~～〜]\s*', '〜', raw)
        fixed, pr = checker.fix(raw)
        # IPA の日本語の文の「，」は全角（数字の 1,000 だけは半角のまま）
        fixed = re.sub(r',(?!\d{3}(?!\d))', '，', fixed)
        fixed = re.sub(r'([｛{（(［\[]) +| +([｝}）)］\]])', r'\1\2', fixed)
        fixed = re.sub(r'(?<=[^\x00-\x7F]) +| +(?=[^\x00-\x7F])', '', fixed)
        # 「新人：」「機能：」のコロンも全角
        fixed = re.sub(r'(?<=[^\x00-\x7F]):|:(?=[^\x00-\x7F])', '：', fixed)
        # 引用符は IPA では “ ” （読み取りでは " になる）。組にならなければ画像
        if '"' in fixed:
            if fixed.count('"') % 2:
                pr = pr + ['引用符が組にならない']
            k = [0]

            def q(m):
                k[0] += 1
                return '“' if k[0] % 2 else '”'
            fixed = re.sub('"', q, fixed)
        reads[tag] = (fixed, pr)
    a_text, a_pr = reads['A']
    probs += a_pr
    if a_text is not None:
        heading = re.fullmatch(r'〔[^〕]+〕', a_text)
        if not heading and not re.search(r'[。：）〕]$', a_text):
            probs.append('段落の終わりが「。」でない')
        if heading and len(par.rows) > 1:
            probs.append('見出しが2行')
    if a_text is not None:
        probs += ascii_problems(a_text, checker)
    same = sum(1 for t, pr in reads.values() if t == a_text and not pr)
    # 英字・数字は読み違いが多い（I → 1・19、l → 1、o → 0、× → ><）ので、入っていれば3つとも同じでなければだめ
    need = 3 if a_text is not None and re.search(r'[A-Za-z0-9]', a_text) else 2
    if same < need:
        probs.append(f'3つの読み取りのうち同じ文が {same}（{need} 必要）')
    par.text = a_text
    par.problems = probs
    par.reads = {k: v[0] for k, v in reads.items()}
    return not probs


def ascii_problems(t, checker):
    """文の中の英字・数字・記号のあやしいところ（実際の読み違いから作った）"""
    out = []
    if re.search(r'[<>＜＞]', t):
        out.append('記号 < > （× の読み違い？）')
    for w in re.findall(r'[A-Za-z0-9]+', t):
        if re.search(r'[A-Za-z]', w) and re.search(r'\d', w) and w not in checker.ascii:
            out.append(f'英字と数字がまざった言葉: {w}')  # Alloc → A110C
    if re.search(r'(?<![A-Za-z0-9.])\d+\s+[A-Za-z](?![A-Za-z])|(?<![A-Za-z])[A-Za-z]\s*[,，]\s*\d+(?![\d.])', t):
        out.append('1字の英字のとなりに数字（I → 1 の読み違い？）')  # C，I，A → C, 19 A
    # 大文字と小文字が同じ形の英字が1字だけあると、3つとも同じでも大小が逆のことがある（配列S → s、W → w）
    m = re.search(r'(?<![A-Za-z])[CcKkOoPpSsUuVvWwXxZz](?![A-Za-z])', t)
    if m:
        out.append(f'1字の英字 {m.group()}（大文字か小文字か決められない）')
    return out


# ---------------------------------------------------------------- 画像


class Ctx:
    def __init__(self, P, img_dir, prefix):
        self.P = P
        self.img_dir = img_dir
        self.prefix = prefix
        self.n = 0

    def save(self, segs, name=None):
        """segs = [(p, y0, y1)]（A の座標）。黒い点がなければ None"""
        pa = self.P['A']
        segs = [(p, y0, y1) for p, y0, y1 in segs if y1 - y0 > 2]
        useful = []
        for p, y0, y1 in segs:
            box = pa[p].content_box(y0, y1)
            # 字1つより小さい点（ごみ・はぐれたふりがな）だけなら入れない
            if box and (box[3] - box[1] >= 0.6 * pa[p].unit or box[2] - box[0] >= 1.5 * pa[p].unit):
                useful.append((p, y0, y1))
        if not useful:
            return None
        if name is None:
            self.n += 1
            name = f'{self.prefix}_{self.n}.png'
        pages = [pa[p] for p, _, _ in useful]
        idx = {id(pg): i for i, pg in enumerate(pages)}
        ok = eo.crop_band(pages, [(idx[id(pa[p])], y0, y1) for p, y0, y1 in useful],
                          os.path.join(self.img_dir, name))
        return name if ok else None


def build_blocks(ctx, start, end, checker, report, blank_header=None):
    """start〜end の間を、文字の段落と画像のブロックにする"""
    P = ctx.P
    pa = P['A']
    items = rows_in(pa, start, end)
    pars = paragraphs(pa, items)
    good = [par for par in pars if check_para(par, P, checker)]
    for par in pars:
        if par not in good:
            report.append({'text': (par.text or '')[:40], 'problems': par.problems[:4]})
    blocks = []
    pos = start
    pending = []  # 画像にする範囲 [(p, y0, y1)]

    def flush():
        if pending:
            name = ctx.save(list(pending))
            if name:
                blocks.append({'type': 'image', 'src': name})
            pending.clear()

    def gap(a, b):
        """a〜b（文字の段落のない範囲）を pending に入れる"""
        (p0, y0), (p1, y1) = a, b
        for p in range(p0, p1 + 1):
            pg = pa[p]
            lo = y0 if p == p0 else page_top(pg)
            hi = y1 if p == p1 else page_bottom(pg)
            hi = min(hi, page_bottom(pg))
            if hi - lo > 0.3 * pg.unit:
                pending.append((p, lo, hi))

    for par in good:
        p0, r0 = par.rows[0]
        p1, r1 = par.rows[-1]
        u0, u1 = pa[p0].unit, pa[p1].unit
        gap(pos, (p0, r0.y - 0.3 * u0))
        flush()
        blocks.append({'type': 'text', 'text': par.text})
        pos = (p1, r1.y2 + 0.3 * u1)
    gap(pos, end)
    flush()
    return blocks


# ---------------------------------------------------------------- 解答群


def letters_of(heading):
    """「d〜f に関する解答群」→ ['d','e','f']。「解答群」だけ → []。読めなければ None"""
    s = unicodedata.normalize('NFKC', heading).replace(' ', '')
    if 'に関する' not in s:
        return [] if re.fullmatch(r'解答群', s) else None
    head = s.split('に関する')[0]
    if not re.fullmatch(r'[a-z,，、及びと〜~～\-－]+', head):
        return None
    out = []
    for m in re.finditer(r'([a-z])(?:[〜~～\-－]([a-z]))?', head):
        a, b = m.group(1), m.group(2) or m.group(1)
        if b < a:
            return None
        out += [chr(c) for c in range(ord(a), ord(b) + 1)]
    return out or None


def ocr_labels(pages, start, end):
    """OCR で読めたラベル [(字, x, yc)]（その読み取りの座標）"""
    out = []
    for p, r in rows_in(pages, start, end):
        u = pages[p].unit
        ws = r.words
        for i, w in enumerate(ws):
            if len(w.t) != 1:
                continue
            c = LABEL_FIX.get(w.t, w.t)
            if c not in KANA_SEQ:
                continue
            if i > 0 and w.x - ws[i - 1].x2 < 0.9 * u:
                continue  # 前の字とつながっている → 言葉の一部
            if i + 1 < len(ws) and ws[i + 1].x - w.x2 < 0.25 * u:
                continue  # ラベルのあとには少しすき間がある
            out.append((p, c, w.x, w.yc))
    return out


def ink_lines(pg, y0, y1, heading=True):
    """解答群の範囲の黒い点を行に分け、行ごとに字のかたまり（すき間 1.6 字以上で区切る）を出す。
    [(行の上, 行の下, [(x0, x1, ラベルらしいか)])]。heading なら1行目（見出し）は入れない"""
    u = pg.unit
    band = pg.ink[int(y0):int(y1), pg.x_lo:pg.x_hi]
    prof = band.sum(1)
    lines, cur = [], None
    for i, v in enumerate(list(prof) + [0]):
        if v > 0 and cur is None:
            cur = i
        elif v == 0 and cur is not None:
            if lines and cur - lines[-1][1] < 0.25 * u:
                lines[-1][1] = i
            else:
                lines.append([cur, i])
            cur = None
    lines = [l for l in lines if l[1] - l[0] >= 0.45 * u]
    out = []
    for l0, l1 in lines:
        cols = band[l0:l1].sum(0)
        blobs, cur = [], None
        for i, v in enumerate(list(cols) + [0]):
            if v > 0 and cur is None:
                cur = i
            elif v == 0 and cur is not None:
                if blobs and cur - blobs[-1][1] < 0.25 * u:
                    blobs[-1][1] = i
                else:
                    blobs.append([cur, i])
                cur = None
        # 小さな点（ごみ）は入れない
        blobs = [b for b in blobs if b[1] - b[0] >= 0.12 * u or cols[b[0]:b[1]].sum() > 30]
        clusters = []
        for b in blobs:
            if clusters and b[0] - clusters[-1][-1][1] < 1.6 * u:
                clusters[-1].append(b)
            else:
                clusters.append([b])
        items = []
        for c in clusters:
            w0 = c[0][1] - c[0][0]
            label_like = 0.45 * u <= w0 <= 1.4 * u and (len(c) == 1 or c[1][0] - c[0][1] >= 0.6 * u)
            items.append((pg.x_lo + c[0][0], pg.x_lo + c[-1][1], label_like))
        out.append((y0 + l0, y0 + l1, items))
    return out[1:] if heading else out


def blob_height(band, l0, l1, x0, x1):
    rows = band[l0:l1, x0:x1].sum(1)
    idx = [i for i, v in enumerate(rows) if v > 0]
    return idx[-1] - idx[0] + 1 if idx else 0


def grid_items(pa, start, end, heading):
    """表でない解答群の選択肢の場所 [(p, y0, y1, x0, x1)]。ラベルの場所は
    OCR で読めたラベルの列、または字1つ分の大きさのかたまり（すぐあとのかたまりが中身）。確かめられなければ (None, 理由)"""
    lines = []
    for p, y0, y1 in segs_of(pa, start, end):
        lines += [(p,) + ln for ln in ink_lines(pa[p], y0, y1, heading=heading and p == start[0])]
    if not lines:
        return None, 'かたまりがない'
    return lines, None


def table_items(pg, y0, y1):
    """解答群が表のとき、1列目に字がある行 [(y0, y1, x0, x1)]。表でなければ None"""
    import numpy as np
    u = pg.unit
    band = pg.ink[int(y0):int(y1), pg.x_lo:pg.x_hi]
    if band.size == 0:
        return None
    padded = np.zeros((band.shape[0], band.shape[1] + 2), np.int8)
    padded[:, 1:-1] = band
    d = np.diff(padded, axis=1)
    rules = []  # (行, 始まり, 終わり)
    for i in range(band.shape[0]):
        st = np.where(d[i] == 1)[0]
        en = np.where(d[i] == -1)[0]
        if len(st):
            k = int(np.argmax(en - st))
            if en[k] - st[k] >= 5 * u:
                rules.append((i, int(st[k]), int(en[k])))
    lines = []
    for i, x0, x1 in rules:
        if lines and i - lines[-1][1] <= 3:
            lines[-1][1] = i
        else:
            lines.append([i, i, x0, x1])
    if len(lines) < 3:
        return None
    tx0 = min(l[2] for l in lines)
    tx1 = max(l[3] for l in lines)
    top, bot = lines[0][1] + 1, lines[-1][0]
    colfill = band[top:bot, tx0:tx1].mean(0)
    vcols = [i for i, v in enumerate(colfill) if v > 0.8]
    vlines = []
    for i in vcols:
        if vlines and i - vlines[-1][1] <= 3:
            vlines[-1][1] = i
        else:
            vlines.append([i, i])
    if len(vlines) < 2:
        return None
    cx0, cx1 = tx0 + vlines[0][1] + 1, tx0 + vlines[1][0]
    if not 0.8 * u <= cx1 - cx0 <= 3.5 * u:
        return None  # 1列目がラベルの列（字1〜2つ分）でない → 解答群の表ではない（中身の四角など）
    pad = int(0.15 * u)
    out = []
    for k in range(len(lines) - 1):
        ry0, ry1 = lines[k][1] + 1, lines[k + 1][0]
        if ry1 - ry0 < 0.6 * u:
            continue
        cell = band[ry0 + pad:ry1 - pad, cx0 + pad:cx1 - pad]
        if cell.sum() > 20:
            out.append((y0 + ry0, y0 + ry1, pg.x_lo + cx0, pg.x_lo + cx1))
    return out


def label_count(P, start, end, heading=True):
    """解答群の ア・イ・ウ… の数。確かめられなければ (None, 理由)。
    選択肢の場所（表なら1列目に字がある行、表でなければ字のかたまり）を黒い点から決めて、
    OCR で読めたラベルが全部、順番どおりの場所にあり、最後の選択肢のラベルも読めているか確かめる"""
    pa = P['A']
    ocr = []  # (p, 字, x, yc) A の座標
    for t in TAGS:
        for p, c, x, yc in ocr_labels(P[t], scale_pos(P, t, start), scale_pos(P, t, end)):
            s = P[t][p].W / pa[p].W
            ocr.append((p, c, x / s, yc / s, t))
    if not ocr:
        return None, 'ラベルが1つも読めない'
    items = []  # (p, y0, y1, x0, x1)
    tables = [(p, table_items(pa[p], y0, y1)) for p, y0, y1 in segs_of(pa, start, end)]
    if any(tb is not None for _, tb in tables):
        if sum(tb is not None for _, tb in tables) != 1 or len(tables) != 1:
            return None, '表がページをまたぐ'
        p, tb = tables[0]
        items = [(p, ry0, ry1, cx0, cx1) for ry0, ry1, cx0, cx1 in tb]
    else:
        lines, why = grid_items(pa, start, end, heading)
        if lines is None:
            return None, why
        label_xs = []
        for p, c, x, yc, t in ocr:
            label_xs.append(x)
        for li, (lp, ly0, ly1, its) in enumerate(lines):
            u = pa[lp].unit
            band = pa[lp].ink
            # 前の選択肢の続きの行: ラベルの列（読めたラベル・前の行までの選択肢）より右から始まり、どの列にもない
            known = label_xs + [it[3] for it in items]
            x0 = its[0][0]
            if items and x0 > min(known) + 0.5 * u and not any(abs(x0 - k) < 0.5 * u for k in known):
                continue
            is_lab = []
            for cx0, cx1, lab in its:
                near_ocr = any(abs(cx0 - x) < 0.5 * u for x in label_xs)
                h = blob_height(band, int(ly0), int(ly1), int(cx0), int(min(cx1, cx0 + 1.4 * u)))
                is_lab.append(lab and (near_ocr or h >= 0.6 * u))
            if not any(is_lab):
                # 前の選択肢の続きの行
                if items and len(its) == 1 and its[0][0] > min(it[3] for it in items) + 0.5 * u:
                    continue
                return None, f'{li + 1}行目にラベルがない'
            ci = 0
            while ci < len(its):
                cx0, cx1, lab = its[ci]
                if is_lab[ci]:
                    items.append((lp, ly0, ly1, cx0, cx0 + 1.4 * u))
                    # ラベルだけのかたまり → 次のかたまりが中身
                    if cx1 - cx0 <= 1.4 * u and ci + 1 < len(its):
                        ci += 1
                    ci += 1
                    continue
                return None, f'{li + 1}行目に、ラベルでも中身でもないかたまりがある'
    if not items:
        return None, '選択肢が見つからない'
    matched = set()
    for p, c, x, yc, t in ocr:
        u = pa[p].unit
        hit = [k for k, (ip, y0, y1, x0, x1) in enumerate(items)
               if ip == p and y0 - 0.3 * u <= yc <= y1 + 0.3 * u and x0 - 0.5 * u <= x <= x1]
        if not hit:
            continue  # 中身の中の字（シンクライアント の シ など）
        if len(hit) > 1:
            return None, f'{t} の {c} の場所があいまい'
        if hit[0] != KANA_SEQ.index(c):
            return None, f'{t} の {c} が {hit[0] + 1} 番目にある'
        matched.add(hit[0])
    n = len(items)
    if n > len(KANA_SEQ):
        return None, '多すぎる'
    if n - 1 not in matched:
        return None, f'最後の選択肢（{KANA_SEQ[n - 1]}）のラベルが読めない'
    if 0 not in matched and len(matched) < 2:
        return None, 'ラベルが少ししか読めない'
    return n, None


# ---------------------------------------------------------------- 1問（問1 または 問8）


def scale_pos(P, tag, pos):
    p, y = pos
    return p, y * P[tag][p].W / P['A'][p].W


def find_parts(P, first, last, q):
    """見出しの行・設問の行・解答群の行（A の位置）"""
    pa = P['A']
    rows = rows_in(pa, (first, 0), (last, 1e9))
    # 見出し: 「次の問Nは必須問題です」の行の次の行
    head = None
    for k, (p, r) in enumerate(rows):
        if p == first and '必須' in ntext(r) and k + 1 < len(rows):
            head = rows[k + 1]
            break
    if head is None:
        raise ValueError('見出しの行が見つからない')
    # 設問の行・解答群の見出しは、3つの読み取りのどれかで読めればよい（1つだけ読めないことがある）
    found = []  # (p, y（A の座標）, 種類, 中身)
    for tag in TAGS:
        for p in range(first, last + 1):
            pg, pg_a = P[tag][p], pa[p]
            s = pg.W / pg_a.W
            for r in pg.rows:
                y = r.y / s
                if (p, y) <= (head[0], head[1].y + 0.5 * pg_a.unit):
                    continue
                t = ntext(r)
                m = SETSUMON.match(t)
                if m and r.x < pg.W * 0.2:
                    found.append((p, y, 'set', int(m.group(1)) if m.group(1) else None, tag))
                elif '解答群' in t and '選べ' not in t and 'から' not in t and len(t) < 30:
                    found.append((p, y, 'group', t, tag))
    sets, groups = [], []
    for kind, dest in (('set', sets), ('group', groups)):
        items = sorted(f for f in found if f[2] == kind)
        clusters = []
        for f in items:
            if clusters and clusters[-1][-1][0] == f[0] and f[1] - clusters[-1][-1][1] < pa[f[0]].unit:
                clusters[-1].append(f)
            else:
                clusters.append([f])
        for c in clusters:
            p = c[0][0]
            # A の行があればその位置、なければ読めた位置
            a_rows = [r for r in pa[p].rows if abs(r.y - min(f[1] for f in c)) < pa[p].unit]
            y = a_rows[0].y if a_rows else min(f[1] for f in c)
            vals = [f[3] for f in c]
            if kind == 'set':
                nums = {v for v in vals if v is not None}
                if len(nums) > 1:
                    raise ValueError(f'設問の番号が読み取りで違う: {vals}')
                dest.append((p, y, nums.pop() if nums else None))
            else:
                # 見出しの中身は A を優先、なければ ほかの読み取り
                by_tag = {f[4]: f[3] for f in c}
                dest.append((p, y, [by_tag[t] for t in TAGS if t in by_tag]))
    return head, sets, groups


def process_question(eid, q, first, last, P, answers, checker, img_dir, report):
    pa = P['A']
    head, sets, groups = find_parts(P, first, last, q)
    qid0 = f'{eid}_pm{q:02d}'
    ctx = Ctx(P, img_dir, qid0)
    rep = report.setdefault(f'問{q}', {'paragraph_images': [], 'skipped': [], 'notes': []})
    end = (last, page_bottom(pa[last]))
    hp, hr = head
    # 見出しの「問N」を除いた文を、本文の最初の段落として扱う（「問N」は画像にも入れない）
    hl = eo.header_len(hr, q)
    start = (hp, hr.y - 0.3 * pa[hp].unit)
    first_set = (sets[0][0], sets[0][1] - 0.3 * pa[sets[0][0]].unit) if sets else end
    if hl:
        ws = hr.words[hl:]
        hr2 = eo.Row(ws, pa[hp].unit)
        hr2.is_header = True
        pa[hp].rows = [hr2 if r is hr else r for r in pa[hp].rows]
        for w in hr.words[:hl]:
            pa[hp].img[int(w.y - 2):int(w.y2 + 3), int(w.x - 2):int(w.x2 + 3)] = 255
            pa[hp].ink[int(w.y - 2):int(w.y2 + 3), int(w.x - 2):int(w.x2 + 3)] = False
    else:
        rep['notes'].append('見出しの「問N」が読めない（画像に問番号が入る）')
    stem = build_blocks(ctx, start, first_set, checker, rep['paragraph_images'])

    # 設問ごと
    by_sq = {}
    for a in answers:
        by_sq.setdefault(a['sq'], []).append(a)
    if list(by_sq) == [None] and len(sets) == 1:
        sets = [(sets[0][0], sets[0][1], None)]
    if list(by_sq) == [None] and not sets:
        # 設問が1つだけで「設問」の行がない形はない前提。あればエラーで知らせる
        pass
    nums = [s[2] for s in sets]
    if sorted(by_sq, key=lambda x: x or 0) != sorted(nums, key=lambda x: x or 0):
        raise ValueError(f'問{q}: 設問の番号が合わない PDF={nums} 解答={list(by_sq)}')
    out = []
    shared = []  # 前の設問のあとに出てくる説明
    for k, (sp, sy, sq) in enumerate(sets):
        s_start = (sp, sy - 0.3 * pa[sp].unit)
        s_end = (sets[k + 1][0], sets[k + 1][1] - 0.3 * pa[sets[k + 1][0]].unit) if k + 1 < len(sets) else end
        gs = [(gp, gy, gt) for gp, gy, gt in groups if s_start <= (gp, gy) < s_end]
        if not gs:
            # 見出しが読めない → 設問の文の最後の行（「選べ。」）のすぐ下から
            last = None
            for p, r in rows_in(pa, s_start, s_end):
                if re.search(r'選べ。$', ntext(r)):
                    last = (p, r)
                    break
            if last is None:
                rep['skipped'].append(f'設問{sq}: 解答群が見つからない')
                continue
            gs = [(last[0], last[1].y2 + 0.3 * pa[last[0]].unit + 0.3 * pa[last[0]].unit, ['?'])]
            rep['notes'].append(f'設問{sq}: 解答群の見出しが読めないので、設問の文のすぐ下からにした')
        # 解答群の範囲: 見出しから、大きなすき間（空いた行）・ページの終わり・次の見出しのどれか早いところまで
        granges = []
        for j, (gp, gy, gt) in enumerate(gs):
            g0 = (gp, gy - 0.3 * pa[gp].unit)
            limit = (gs[j + 1][0], gs[j + 1][1] - 0.3 * pa[gs[j + 1][0]].unit) if j + 1 < len(gs) else s_end
            granges.append((g0, group_end(pa, g0, limit), gt))
        # 設問の文: 設問の始まりから最初の解答群まで、解答群の間の文も（上からの順）
        s_blocks = build_blocks(ctx, s_start, granges[0][0], checker, rep['paragraph_images'])
        for j in range(1, len(granges)):
            s_blocks += build_blocks(ctx, granges[j - 1][1], granges[j][0], checker, rep['paragraph_images'])
        # 最後の解答群のあと、次の設問までの文は、あとの設問のための説明（あとの設問の全部に出す）
        later = build_blocks(ctx, granges[-1][1], s_end, checker, rep['paragraph_images'])
        rows_sq = by_sq[sq]
        blanks = [a['blank'] for a in rows_sq]
        # 解答群と空欄の対応
        # 見出しの字（a, b …）は読み取りで違うことがある（d / c,d）。空欄を全部、ちょうど1回ずつ
        # ふくむ組み合わせがあれば、それを使う（なければ A の読み取りを優先）
        cands = []
        for _, _, gts in granges:
            ls = [letters_of(t) for t in gts]
            ls = [x for x in ls if x is not None]
            uniq = []
            for x in ls:
                if x not in uniq:
                    uniq.append(x)
            cands.append(uniq or [None])
        letter_sets = [c[0] for c in cands]
        want = sorted(b for b in [a['blank'] for a in by_sq[sq]] if b)
        import itertools
        for combo in itertools.product(*cands):
            if all(combo) and sorted(x for c in combo for x in c) == want:
                letter_sets = list(combo)
                break
        mapping = {}
        if len(granges) == 1 and (letter_sets[0] == [] or letter_sets[0] is None or
                                  set(letter_sets[0]) >= {b for b in blanks if b}):
            for b in blanks:
                mapping[b] = 0
        elif all(ls for ls in letter_sets):
            for j, ls in enumerate(letter_sets):
                for b in ls:
                    mapping[b] = j
        elif len(granges) == len(blanks):
            for j, b in enumerate(blanks):
                mapping[b] = j
            rep['notes'].append(f'設問{sq}: 解答群の見出しが読めないので、順番で空欄に対応させた')
        missing = [b for b in blanks if b not in mapping]
        if missing:
            rep['skipped'].append(f'設問{sq}: 空欄 {missing} の解答群がわからない（見出し {[g[2] for g in granges]}）')
        # 解答群の画像とボタンの数
        g_info = []
        for j, (g0, g1, gt) in enumerate(granges):
            n, why = label_count(P, g0, g1, heading=gt != ['?'])
            rep.setdefault('groups', []).append({'設問': sq, '見出し': gt, 'from': [g0[0], round(g0[1])],
                                                 'to': [g1[0], round(g1[1])], 'count': n, 'why': why})
            # 見出しが「解答群」だけなら、画像には入れない（アプリが「解答群」と出すので2回になる）
            pg0 = g0
            if gt != ['?'] and all(re.fullmatch(r'解答群', unicodedata.normalize('NFKC', t).replace(' ', '')) for t in gt):
                lines = ink_lines(pa[g0[0]], g0[1], g1[1] if g1[0] == g0[0] else page_bottom(pa[g0[0]]), heading=False)
                if len(lines) >= 2:
                    pg0 = (g0[0], (lines[0][1] + lines[1][0]) / 2)
            pic = ctx.save([(p, y0, y1) for p, y0, y1 in segs_of(pa, pg0, g1)],
                           name=f'{qid0}_{sq or 0}_g{j + 1}.png')
            g_info.append((n, pic, why))
        for a in rows_sq:
            b = a['blank']
            tag = f'設問{sq}' + (f' 空欄{b}' if b else '')
            if a['note'] == '順不同':
                rep['skipped'].append(f'{tag}: 順不同（どちらの順でも正解）')
                continue
            if len(a['ans']) != 1 or a['ans'] not in KANA_SEQ:
                rep['skipped'].append(f'{tag}: 正解が1つでない（{a["ans"]}）')
                continue
            if b not in mapping:
                continue
            n, pic, why = g_info[mapping[b]]
            idx = KANA_SEQ.index(a['ans'])
            if n is None or pic is None or idx >= n:
                why = why or (f'{n}個なのに正解が {a["ans"]}' if n else '画像がない')
                rep['skipped'].append(f'{tag}: 解答群の ア〜 の数がわからない（{why}）')
                continue
            blocks = list(stem) + list(shared) + list(s_blocks)
            if b:
                blocks.append({'type': 'text', 'text': f'［{b}］に入れる正しい答えを，解答群の中から選べ。'})
            qid = f'{qid0}_{sq or 0}{b or ""}'
            out.append({'id': qid, 'q': q, 'sq': sq, 'blank': b, 'blocks': blocks, 'choices': [''] * n,
                        'choicesImage': pic, 'answerIndex': idx})
        shared = shared + later
    return out


def group_end(pa, g0, limit):
    """解答群の終わり: 見出しのあと、字の行の間に 1.8 字以上の空きがあるところ。解答群はページをまたがない"""
    p, y0 = g0
    pg = pa[p]
    u = pg.unit
    y1 = limit[1] if limit[0] == p else page_bottom(pg)
    prof = pg.ink[int(y0):int(y1), pg.x_lo:pg.x_hi].sum(1)
    last_ink = None
    runs = 0  # 見た字の行の数
    for i, v in enumerate(prof):
        if v > 0:
            if last_ink is None or i - last_ink > 0.3 * u:
                runs += 1
            if last_ink is not None and i - last_ink > 1.8 * u:
                # 見出しと最初の選択肢の間は、少し広いことがある（4字分まで）
                if not (runs == 2 and i - last_ink < 4 * u):
                    return (p, y0 + last_ink + 0.5 * u)
            last_ink = i
    return (p, y1) if limit[0] == p else (p, page_bottom(pg))


def segs_of(pa, start, end):
    (p0, y0), (p1, y1) = start, end
    out = []
    for p in range(p0, p1 + 1):
        pg = pa[p]
        lo = y0 if p == p0 else page_top(pg)
        hi = min(y1 if p == p1 else page_bottom(pg), page_bottom(pg))
        if hi > lo:
            out.append((p, lo, hi))
    return out


# ---------------------------------------------------------------- 1試験


def process_exam(eid, pdf_dir, work_dir, out_dir, checker, page_ranges):
    title, year = eo.exam_title(eid)
    pdf = pymupdf.open(os.path.join(pdf_dir, f'{eid}_fe_pm_qs.pdf'))
    ans = read_answers(os.path.join(pdf_dir, f'{eid}_fe_pm_ans.pdf'))
    work = os.path.join(work_dir, eid)
    img_dir = os.path.join(out_dir, 'img')
    os.makedirs(img_dir, exist_ok=True)
    exam_id = f'{eid}_pm'
    report = {}
    out = []
    qs = [8] if year < 2014 else [1, 8]
    for q in qs:
        first, last = page_ranges[eid][f'q{q}']
        P = load_pages(work, first, last, pdf)
        a = [r for r in ans if r['q'] == q]
        try:
            items = process_question(eid, q, first, last, P, a, checker, img_dir, report)
        except ValueError as e:
            report.setdefault(f'問{q}', {})['error'] = str(e)
            print(f'{eid} 問{q}: {e}')
            continue
        for it in items:
            sq = f' 設問{it["sq"]}' if it['sq'] else ''
            text = '\n'.join(b['text'] for b in it['blocks'] if b['type'] == 'text')
            out.append({
                'id': it['id'], 'exam': exam_id, 'year': year, 'subject': '科目B', 'number': q,
                'question': text, 'blocks': it['blocks'], 'choices': it['choices'],
                'choicesImage': it['choicesImage'], 'answerIndex': it['answerIndex'],
                'source': f'出典：{title} 基本情報技術者試験 午後 問{q}{sq}',
                'category': '', 'topic': '', 'explanation': '',
            })
        r = report[f'問{q}']
        r['made'] = len(items)
        r['answers'] = len(a)
    with open(os.path.join(out_dir, exam_id + '.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(work_dir, f'report_pm_{eid}.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    for q in qs:
        r = report.get(f'問{q}', {})
        if 'error' in r:
            continue
        nb = sum(1 for it in out if it['number'] == q for b in it['blocks'])
        print(f'{eid} 問{q}: {r["made"]}/{r["answers"]} 問  文字にならなかった段落 {len(r["paragraph_images"])}  '
              f'抜けた空欄 {len(r["skipped"])}')
    return {'id': exam_id, 'file': exam_id + '.json', 'year': year, 'subject': '科目B',
            'title': f'{title} 午後', 'count': len(out)}


def main():
    args = sys.argv[1:]
    pdf_dir, work_dir, out_dir = args[:3]
    page_ranges = json.load(open(os.path.join(work_dir, 'pages.json'), encoding='utf-8'))
    ids = args[3:] or sorted(page_ranges)
    checker = eo.Checker()
    os.makedirs(out_dir, exist_ok=True)
    index = [process_exam(eid, pdf_dir, work_dir, out_dir, checker, page_ranges) for eid in ids]
    with open(os.path.join(out_dir, 'index_pm.json'), 'w', encoding='utf-8') as f:
        json.dump({'exams': index}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
