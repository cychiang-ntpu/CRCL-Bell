# -*- coding: utf-8 -*-
"""把說明書從主 repo 複製到 manual/，並讓它和網站長得一樣：

    python tools/sync_manual.py [主 repo 的 docs/user 資料夾]

說明書的網頁版與 PDF 是主 repo 的 tools/report/make_pdf.py 產生的（來源是 Markdown）。
這裡做的事：換檔名、把兩份之間的連結改成網站上的檔名，並在說明書頁面套上網站的外殼——
同一份頁面清單（讀 index.html 產生，說明書的章節排在「簡易使用手冊」底下）、
寬螢幕時清單固定在左邊、同樣的字型與底色。index.html 的頁面有增減時要重跑一次。
"""
import io, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "calling_bell", "docs", "user")
DST = os.path.join(HERE, "..", "manual")
NAMES = {"QUICK_START": "quick-start", "USER_GUIDE": "user-guide"}

index = io.open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()
pages = re.findall(r'<section class="page" id="(\w+)"[^>]*data-title="([^"]+)"', index)
groups = dict(re.findall(r"(\w+): '([^']+)'", re.search(r"const GROUPS = \{([^}]*)\}", index).group(1)))
assert pages[0][0] == "home" and len(pages) >= 5 and "manual" in groups, "index.html 的頁面清單讀不出來"

SHELL = u"""<style>
/* 網站的外殼：和首頁同一份清單、同樣的字型與底色 */
body.web { background: #fff; font-family: system-ui, "Noto Sans TC", "Microsoft JhengHei", sans-serif; }
#bar .in { max-width: none; }
#bar .where a { color: #fff; text-decoration: none; }
@media (max-width: 520px) { #bar .count { display: none; } }
#menu .sheet { display: flex; flex-direction: column; width: min(86vw, 360px); }
#menu .sheet > * { flex: none; order: 2; }
#menu .sheet > .mt, #menu .sheet > .s1 { order: 1; }
#menu .sheet > .s3 { order: 3; }
#menu .grp { font-size: .8rem; color: var(--mute); padding: 14px 8px 4px; letter-spacing: .05em; }
#menu a { padding: 11px 8px; font-size: 1.03rem; line-height: 1.4; }
#menu a.sub { padding: 8px 8px 8px 48px; font-size: .97rem; color: var(--accent); }
#menu a.sub::before { content: "\\21B3"; color: var(--mute); margin-right: -4px; }
#menu a.sub.cur { background: var(--accent-soft); font-weight: 700; }
#menu .sheet > a:not(.site) { padding: 7px 8px 7px 62px; font-size: .95rem; gap: 10px; }      /* 說明書的章節 */
#menu .sheet > a:not(.site) .n { width: 24px; height: 24px; font-size: .8rem; background: none; color: var(--mute); border: 1px solid var(--line); }
@media (min-width: 1000px) {
  html { font-size: 18px; }
  #bar button { display: none !important; }
  #bar .in { padding-left: 20px; }
  #menu { display: block; inset: 57px auto 0 0; width: 300px; background: none; z-index: 5; border-right: 1px solid #d5dbe2; }
  #menu .sheet { width: 100%; }
  #out { max-width: 760px; margin-left: calc(300px + max(24px, (100vw - 300px - 760px) / 2)); margin-right: 24px; }
}
@media print { #menu { display: none !important; } #out { margin: 0 auto; } }
</style>
<script>
(function () {
  var PAGES = __PAGES__, GROUPS = __GROUPS__, HERE = __HERE__, T = __T__;
  var menu = document.getElementById('menu'), sheet = menu.querySelector('.sheet'), btn = document.querySelector('#bar button');
  var quick = document.body.classList.contains('quick');
  function add(tag, cls, html, href) {
    var e = document.createElement(tag); e.className = cls; e.innerHTML = html; if (href) e.href = href; sheet.appendChild(e); return e;
  }
  var mt = sheet.querySelector('.mt') || add('div', 'mt', '');
  mt.textContent = T.site;
  var slot = 's1';
  PAGES.forEach(function (p, i) {
    if (GROUPS[p[0]]) add('div', 'grp ' + slot, GROUPS[p[0]]);
    add('a', 'site ' + slot + (i ? '' : ' home'), '<span class="n">' + (i || '\\u2261') + '</span><span>' + p[1] + '</span>', T.home + p[0]);
    if (p[0] === 'manual') {
      add('a', 'site sub ' + slot + (HERE === 'quick-start' ? ' cur' : ''), T.quick, 'quick-start.html');
      add('a', 'site sub ' + slot + (HERE === 'user-guide' ? ' cur' : ''), T.guide, 'user-guide.html');
      slot = 's3';          /* 說明書自己的章節（order 2）排在這裡 */
    }
  });
  if (quick) {              /* 快速開始原本沒有清單：把按鈕接上 */
    btn.style.display = '';
    btn.addEventListener('click', function () { menu.classList.toggle('open'); });
    menu.addEventListener('click', function (e) { if (e.target === menu || e.target.closest('a')) menu.classList.remove('open'); });
  }
})();
</script>
</body>"""

def emit(src_dir, dst_dir, pages, groups, t, pdf):
    """把一個語言的兩份說明書套上網站的外殼，寫到 dst_dir。"""
    os.makedirs(dst_dir, exist_ok=True)
    for src, dst in NAMES.items():
        s = io.open(os.path.join(src_dir, src + ".html"), encoding="utf-8", newline="").read()
        for a, b in NAMES.items():
            s = s.replace('href="%s.html' % a, 'href="%s.html' % b)
        shell = (SHELL.replace("__PAGES__", json.dumps(pages)).replace("__GROUPS__", json.dumps(groups))
                      .replace("__HERE__", json.dumps(dst)).replace("__T__", json.dumps(t)))
        if t.get("font"):
            shell = shell.replace('font-family: system-ui, "Noto Sans TC", "Microsoft JhengHei", sans-serif;', "font-family: %s;" % t["font"])
        i = s.rindex("</body>")
        s = s[:i] + shell + s[i + len("</body>"):]
        io.open(os.path.join(dst_dir, dst + ".html"), "w", encoding="utf-8", newline="").write(s)
        if pdf and os.path.exists(os.path.join(src_dir, src + ".pdf")):
            shutil.copyfile(os.path.join(src_dir, src + ".pdf"), os.path.join(dst_dir, dst + ".pdf"))
        print(os.path.relpath(os.path.join(dst_dir, dst + ".html"), os.path.join(HERE, "..")).replace(os.sep, "/"), len(s))


emit(SRC, DST, pages, groups, {"site": u"CRCL-Bell 眼控叫人鈴", "quick": u"快速開始", "guide": u"簡易使用手冊", "home": "../#"}, True)

# 其他語言：主 repo 的 docs/user/i18n/<語言>/ 有網頁版（make_pdf.py --lang 產生的）才做。
# 網站外殼上的頁名用網站自己那個語言的翻譯（i18n/<語言>/ui.json）；圖不包在檔案裡，
# 所有語言共用 manual/img/（照片縮小成手機夠用的大小，和中文網頁版包進去的一樣）。
FONT = 'system-ui, "Segoe UI", "Noto Sans", "Leelawadee UI", "Noto Sans Thai", "Noto Sans Lao", "Khmer UI", "Noto Sans Khmer", "Myanmar Text", "Noto Sans Myanmar", sans-serif'
used = set()
for code in sorted(os.listdir(os.path.join(SRC, "i18n")) if os.path.isdir(os.path.join(SRC, "i18n")) else []):
    d = os.path.join(SRC, "i18n", code)
    uip = os.path.join(HERE, "..", "i18n", code, "ui.json")
    if code == "zh" or not all(os.path.exists(os.path.join(d, n + ".html")) for n in NAMES) or not os.path.exists(uip):
        continue
    ui = json.load(io.open(uip, encoding="utf-8"))
    emit(d, os.path.join(DST, code), [[pid, ui["pages"][pid]["title"]] for pid, _ in pages], ui["groups"],
         {"site": ui["site"], "quick": ui["quick"], "guide": ui["guide"], "home": "../../?lang=%s#" % code, "font": FONT}, True)
    for n in NAMES:
        used.update(re.findall(r'src="\.\./img/([^"]+)"', io.open(os.path.join(d, n + ".html"), encoding="utf-8").read()))
for rel in sorted(used):
    src, dst = os.path.join(SRC, "images", rel.replace("/", os.sep)), os.path.join(DST, "img", rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if rel.lower().endswith((".jpg", ".jpeg")):
        from PIL import Image
        im = Image.open(src).convert("RGB"); im.thumbnail((1000, 1000)); im.save(dst, "JPEG", quality=80)
    else:
        shutil.copyfile(src, dst)
if used:
    print("img: %d files" % len(used))
