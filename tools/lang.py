# -*- coding: utf-8 -*-
"""網站的多語版本：抽出中文原文、檢查翻譯有沒有漏、產生瀏覽器讀的檔案。

    python tools/lang.py extract          # index.html 的十頁 → i18n/zh/<頁>.html（翻譯的原文）
    python tools/lang.py check [語言…]    # 逐頁比對翻譯與中文原文；有問題就列出來並以 1 結束
    python tools/lang.py accept [語言…]   # 記下「這份翻譯對應的是現在這版中文」（翻完、看過之後才做）
    python tools/lang.py build            # i18n/<語言>/ → lang/<語言>.js（網站實際載入的）

中文是唯一的原文，寫在 index.html。其他語言每頁一個檔案 i18n/<語言>/<頁>.html，
介面上的短句在 i18n/<語言>/ui.json。check 保證的是「沒有漏」：
  - 每一頁、ui.json 的每一個鍵都要有；
  - 每一頁的 HTML 骨架（標籤順序、id、class、href、src）要和中文一模一樣，
    所以少一段、少一列、少一個連結都過不了；
  - 版本號、日期、信箱、網址要一個不少；
  - 不能留著中文字（留著通常就是沒翻到；團隊成員的姓名例外，保留原名）；
  - 中文原文改過之後，舊的翻譯會被標成「過期」，要重翻那一頁再 accept。
它不能保證翻得對不對，那要人看。
"""
import hashlib, io, json, os, re, sys
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "i18n")
LANGS = ["en", "vi", "id", "ms", "fil", "th", "km", "my", "lo", "tet", "pt"]
TEXT_ATTRS = {"alt", "title", "aria-label"}          # 這些屬性是要翻的字，不算骨架
HAN = re.compile(u"[㐀-鿿　-〿＀-￯]")
# 人名沒有本人確認過的拼法，所以保留漢字原名，後面括號附漢語拼音的讀音
NAMES = [u"李忠益", u"林恭緯", u"洪子軒", u"盧穎良", u"王韋智", u"汪澤天"]


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def zh_pages():
    """index.html 裡的頁面：[(id, title, blurb, 內文 HTML)]"""
    s = read(os.path.join(ROOT, "index.html"))
    out = []
    for m in re.finditer(r'<section class="page" id="(\w+)"([^>]*)>\n?(.*?)\n?</section>', s, re.S):
        attrs = dict(re.findall(r'data-(\w+)="([^"]*)"', m.group(2)))
        out.append((m.group(1), attrs.get("title", ""), attrs.get("blurb", ""), m.group(3)))
    assert out and out[0][0] == "home", "index.html 的頁面讀不出來"
    return out


class Skeleton(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.tags, self.text, self.attrtext = [], [], []

    def handle_starttag(self, tag, attrs):
        keep = sorted((k, v) for k, v in attrs if k not in TEXT_ATTRS)
        self.tags.append("<%s%s>" % (tag, "".join(' %s="%s"' % kv for kv in keep)))
        self.attrtext += [v or "" for k, v in attrs if k in TEXT_ATTRS]

    def handle_endtag(self, tag):
        self.tags.append("</%s>" % tag)

    def handle_data(self, data):
        self.text.append(data)


def skeleton(html):
    p = Skeleton(); p.feed(html); p.close()
    return p


TOKENS = [("版本號", r"v\d+\.\d+\.\d+(?:-rc\.\d+)?"), ("日期", r"\d{4}-\d{2}-\d{2}"),
          ("信箱", r"[\w.]+@[\w.]+\w"), ("檔名", r"callbell\.log")]


def compare(zh, tr, where):
    errs, warns = [], []
    a, b = skeleton(zh), skeleton(tr)
    if a.tags != b.tags:
        for i, (x, y) in enumerate(zip(a.tags, b.tags)):
            if x != y:
                errs.append(u"%s：骨架在第 %d 個標籤開始不同，中文是 %s，翻譯是 %s" % (where, i + 1, x, y)); break
        else:
            errs.append(u"%s：標籤數不同，中文 %d 個，翻譯 %d 個" % (where, len(a.tags), len(b.tags)))
    ta, tb = "".join(a.text), "".join(b.text + b.attrtext)
    for name, pat in TOKENS:
        xa, xb = sorted(re.findall(pat, ta)), sorted(re.findall(pat, "".join(b.text)))
        if xa != xb:
            miss = [x for x in set(xa) if xa.count(x) > xb.count(x)]
            extra = [x for x in set(xb) if xb.count(x) > xa.count(x)]
            errs.append(u"%s：%s對不上，少了 %s，多了 %s" % (where, name, miss, extra))
    for n in NAMES: tb = tb.replace(n, "")
    han = HAN.findall(tb)
    if han:
        errs.append(u"%s：還有中文字或全形標點：%s" % (where, "".join(han)[:40]))
    if len(a.attrtext) != len(b.attrtext) or any(not t.strip() for t in b.attrtext):
        errs.append(u"%s：圖片說明（alt）等屬性有缺" % where)
    na, nb = sorted(re.findall(r"\d+(?:\.\d+)?", ta)), sorted(re.findall(r"\d+(?:\.\d+)?", "".join(b.text)))
    if na != nb:
        miss = sorted(set(x for x in na if na.count(x) > nb.count(x)))
        extra = sorted(set(x for x in nb if nb.count(x) > na.count(x)))
        warns.append(u"%s：數字不完全相同（請人看一下），中文多 %s，翻譯多 %s" % (where, miss, extra))
    if len(tb.strip()) < 0.5 * len(ta.strip()):
        warns.append(u"%s：翻譯比中文短很多（%d 對 %d 字）" % (where, len(tb.strip()), len(ta.strip())))
    return errs, warns


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict): out.update(flat(v, pre + k + "."))
        else: out[pre + k] = v
    return out


def digest(s):
    return hashlib.sha1(s.strip().replace("\r\n", "\n").encode("utf-8")).hexdigest()[:16]


def source_hashes():
    h = {pid: digest(read(os.path.join(SRC, "zh", pid + ".html"))) for pid, _, _, _ in zh_pages()}
    h["ui"] = digest(read(os.path.join(SRC, "zh", "ui.json")))
    return h


def cmd_extract():
    pages = zh_pages()
    for pid, title, blurb, html in pages:
        write(os.path.join(SRC, "zh", pid + ".html"), html.strip() + "\n")
    p = os.path.join(SRC, "zh", "ui.json")
    ui = json.loads(read(p))
    ui["pages"] = {pid: ({"title": t, "blurb": b} if b else {"title": t}) for pid, t, b, _ in pages}
    write(p, json.dumps(ui, ensure_ascii=False, indent=2) + "\n")
    print("extract: %d pages" % len(pages))


def check(code, quiet=False):
    errs, warns = [], []
    zh_ui = flat(json.loads(read(os.path.join(SRC, "zh", "ui.json"))))
    d = os.path.join(SRC, code)
    try:
        ui = flat(json.loads(read(os.path.join(d, "ui.json"))))
    except Exception as e:
        ui = {}; errs.append(u"ui.json 讀不出來：%s" % e)
    for k, v in zh_ui.items():
        if k not in ui or not str(ui[k]).strip():
            errs.append(u"ui.json 少了 %s" % k); continue
        if k == "name": continue
        for ph in re.findall(r"\{\w+\}", v):
            if ph not in ui[k]: errs.append(u"ui.json 的 %s 少了 %s" % (k, ph))
        e, w = compare(v, ui[k], "ui.json:" + k); errs += e; warns += [x for x in w if u"短很多" not in x]
    for k in ui:
        if k not in zh_ui: errs.append(u"ui.json 多了不認得的鍵 %s" % k)
    for pid, _, _, _ in zh_pages():
        zh = read(os.path.join(SRC, "zh", pid + ".html"))
        p = os.path.join(d, pid + ".html")
        if not os.path.exists(p):
            errs.append(u"少了 %s.html" % pid); continue
        e, w = compare(zh, read(p), pid + ".html"); errs += e; warns += w
    sp = os.path.join(d, "SOURCE.json")
    stale = []
    if os.path.exists(sp):
        was, now = json.loads(read(sp)), source_hashes()
        stale = [k for k in now if was.get(k) != now[k]]
        for k in stale: errs.append(u"%s 的中文原文改過了，這一份翻譯過期，要重翻再 accept" % k)
    if not quiet:
        for x in errs: print(u"  ✗ " + x)
        for x in warns: print(u"  ? " + x)
        print(u"%s: %d 個錯誤，%d 個提醒" % (code, len(errs), len(warns)))
    return errs, warns


def cmd_accept(codes):
    for c in codes:
        errs, _ = check(c, quiet=True)
        errs = [e for e in errs if u"過期" not in e]
        assert not errs, u"%s 還有 %d 個錯誤，先修好（python tools/lang.py check %s）" % (c, len(errs), c)
        write(os.path.join(SRC, c, "SOURCE.json"), json.dumps(source_hashes(), indent=1, sort_keys=True) + "\n")
        print("accept: " + c)


def cmd_build(codes):
    order = [pid for pid, _, _, _ in zh_pages()]
    for c in codes:
        d = os.path.join(SRC, c)
        if not os.path.exists(os.path.join(d, "ui.json")): continue
        errs, _ = check(c, quiet=True)
        assert not errs, u"%s 有 %d 個錯誤，不產生（python tools/lang.py check %s）" % (c, len(errs), c)
        ui = json.loads(read(os.path.join(d, "ui.json")))
        pages = {pid: read(os.path.join(d, pid + ".html")).strip() for pid in order}
        js = u"/* 由 tools/lang.py build 從 i18n/%s/ 產生，不要直接改這個檔 */\n(window.CRCL_LANGS = window.CRCL_LANGS || {})[%s] = %s;\n" % (
            c, json.dumps(c), json.dumps({"ui": ui, "pages": pages, "manuals": os.path.exists(os.path.join(ROOT, "manual", c, "user-guide.html"))}, ensure_ascii=False, indent=0).replace("</", "<\\/"))
        write(os.path.join(ROOT, "lang", c + ".js"), js)
        print("build: lang/%s.js %d KB" % (c, len(js.encode("utf-8")) // 1024))


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    cmd, codes = (sys.argv[1] if len(sys.argv) > 1 else ""), (sys.argv[2:] or LANGS)
    if cmd == "extract": cmd_extract()
    elif cmd == "check": sys.exit(1 if any(check(c)[0] for c in codes) else 0)
    elif cmd == "accept": cmd_accept(codes)
    elif cmd == "build": cmd_build(codes)
    else: sys.stdout.write(__doc__); sys.exit(2)
