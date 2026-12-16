# -*- coding: utf-8 -*-
"""把頁尾的「網站最後更新」對齊〈網站更新紀錄〉的第一列：

    python tools/stamp.py

網站內容有實質修改時，先在 index.html 的〈網站更新紀錄〉（id="sitelog" 那張表）最上面加一列
（或在當天那一列補一句），再跑這支程式。它只做兩件事：
  1. 頁尾的日期改成那張表第一列的日期；
  2. 頁尾的軟體版本改成〈版本紀錄〉（id="changelog" 後面那張表）第一列的版本。
日期只有一個來源（那張表），頁尾不會和紀錄對不起來。
"""
import io, os, re, sys

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "index.html")
s = io.open(P, encoding="utf-8", newline="").read()

log = re.search(r'id="sitelog".*?<table class="log">\s*<tr><th>(\d{4})-(\d{2})-(\d{2})</th>', s, re.S)
ver = re.search(r'id="changelog".*?<table class="log">\s*<tr><th>(v[\d.]+)</th>', s, re.S)
assert log and ver, "找不到〈網站更新紀錄〉或〈版本紀錄〉的第一列"
y, m, d = log.groups()
iso = "%s-%s-%s" % (y, m, d)
new = (u'<p class="rev" id="rev"><span class="rev-zh">網站最後更新：<time datetime="%s">%s 年 %d 月 %d 日</time> · '
       u'軟體最新版本 <a href="#changelog">%s</a> · <a href="#sitelog">網站更新紀錄</a></span>'
       u'<span class="rev-x">Last updated: <time datetime="%s">%s</time> · Software %s</span></p>'
       % (iso, y, int(m), int(d), ver.group(1), iso, iso, ver.group(1)))
out, n = re.subn(r'<p class="rev" id="rev">.*?</p>', lambda _: new, s, flags=re.S)
assert n == 1, "頁尾沒有 <p class=\"rev\" id=\"rev\">"
if out != s:
    io.open(P, "w", encoding="utf-8", newline="").write(out)
sys.stdout.write("stamp: %s %s%s\n" % (iso, ver.group(1), "" if out != s else " (no change)"))
