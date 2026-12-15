# -*- coding: utf-8 -*-
"""把說明書從主 repo 複製到 manual/，並接上網站：

    python tools/sync_manual.py [主 repo 的 docs/user 資料夾]

說明書的網頁版與 PDF 是主 repo 的 tools/report/make_pdf.py 產生的（來源是 Markdown）。
這裡只做三件事：換檔名、把兩份之間的連結改成網站上的檔名、加上「回 CRCL-Bell 網站」。
"""
import io, os, shutil, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "calling_bell", "docs", "user")
DST = os.path.join(os.path.dirname(__file__), "..", "manual")
NAMES = {"QUICK_START": "quick-start", "USER_GUIDE": "user-guide"}

BACK = u"""<style>@media (max-width: 520px) { #bar .count { display: none; } }</style>
<script>
/* 網站加的：回 CRCL-Bell 網站（清單最後一項、導覽列右邊） */
(function () {
  var sheet = document.querySelector('#menu .sheet'), bar = document.querySelector('#bar .in');
  if (sheet && sheet.children.length) {
    var a = document.createElement('a'); a.href = '../'; a.className = 'home';
    a.innerHTML = '<span class="n">\\u2190</span><span>\\u56de CRCL-Bell \\u7db2\\u7ad9</span>'; sheet.appendChild(a);
  }
  if (bar) {
    var b = document.createElement('a'); b.href = '../'; b.textContent = '\\u7db2\\u7ad9';
    b.setAttribute('aria-label', '\\u56de CRCL-Bell \\u7db2\\u7ad9');
    b.style.cssText = 'flex:none;color:#fff;font-size:.85rem;text-decoration:none;padding:8px 10px;border:1px solid rgba(255,255,255,.6);border-radius:8px';
    bar.appendChild(b);
  }
})();
</script>
</body>"""

for src, dst in NAMES.items():
    s = io.open(os.path.join(SRC, src + ".html"), encoding="utf-8", newline="").read()
    for a, b in NAMES.items():
        s = s.replace('href="%s.html' % a, 'href="%s.html' % b)
    i = s.rindex("</body>")
    s = s[:i] + BACK + s[i + len("</body>"):]
    io.open(os.path.join(DST, dst + ".html"), "w", encoding="utf-8", newline="").write(s)
    shutil.copyfile(os.path.join(SRC, src + ".pdf"), os.path.join(DST, dst + ".pdf"))
    print(dst, len(s))
