# -*- coding: utf-8 -*-
"""把說明書凍結一份給某個軟體版本，之後不再改動。

    python tools/freeze_manual.py 1.1.1            # 把現在 manual/ 裡的那一份存成 manual/v1.1.1/
    python tools/freeze_manual.py 1.1.0 947585a    # 從網站 repo 的某個 commit 取回當時的 manual/ 來存

為什麼：manual/ 永遠是最新版的說明書。使用者的機器不一定更新了，要能找到和自己版本相符的那一份。
發新版時的順序：先把上一版凍結（如果還沒凍結），再用 sync_manual.py 換上新的；新版本發布後也凍結一份。

存檔裡有：中文的網頁版與 PDF、各語言的網頁版、圖（manual/img 的複本）。
各語言的 PDF 不存（一版約 50 MB，網站放不了幾版）；要保留請掛在那一版的發布頁。
每一頁最下面會多一條固定的說明：這是哪個版本的存檔、最新版在哪裡。
index.html 的 MANUAL_VERSIONS 清單也會更新（「怎麼用」那一頁的「其他版本的說明書」讀它）。
"""
import io, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MAN = os.path.join(ROOT, "manual")
NAMES = ("quick-start", "user-guide")
BAR = (u'<div style="position:fixed;left:0;right:0;bottom:0;z-index:50;background:#fff7d6;border-top:1px solid #d9b100;'
       u'padding:8px 14px;font-size:.9rem;line-height:1.4;text-align:center">%s <a href="%s">%s</a></div>'
       u'<div style="height:60px"></div>')


def page(html, depth_add, version, note, latest, href):
    """修連結（多了一層資料夾）、加上存檔說明。"""
    html = html.replace('"home": "../#"', '"home": "../../#"').replace("'../#' + p[0]", "'../../#' + p[0]")
    html = html.replace('"home": "../../?lang=', '"home": "../../../?lang=')
    bar = BAR % (note.replace("{version}", version), href, latest)
    i = html.rindex("</body>")
    return html[:i] + bar + html[i:]


def main():
    version = sys.argv[1].lstrip("v")
    commit = sys.argv[2] if len(sys.argv) > 2 else None
    dst = os.path.join(MAN, "v" + version)
    assert not os.path.exists(dst), u"%s 已經存在。存檔不重做；真的要重做請先自己刪掉它。" % dst
    zh_ui = json.load(io.open(os.path.join(ROOT, "i18n", "zh", "ui.json"), encoding="utf-8"))
    langs = []
    os.makedirs(dst)
    if commit:      # 舊版本：從歷史取回，只有當時有的東西（中文）
        for n in NAMES:
            for ext in ("html", "pdf"):
                data = subprocess.run(["git", "show", "%s:manual/%s.%s" % (commit, n, ext)], cwd=ROOT, check=True, capture_output=True).stdout
                if ext == "html":
                    data = page(data.decode("utf-8"), 1, version, zh_ui["manual_archived"], zh_ui["manual_latest"], "../%s.html" % n).encode("utf-8")
                open(os.path.join(dst, "%s.%s" % (n, ext)), "wb").write(data)
    else:
        for n in NAMES:
            s = io.open(os.path.join(MAN, n + ".html"), encoding="utf-8", newline="").read()
            io.open(os.path.join(dst, n + ".html"), "w", encoding="utf-8", newline="").write(
                page(s, 1, version, zh_ui["manual_archived"], zh_ui["manual_latest"], "../%s.html" % n))
            shutil.copyfile(os.path.join(MAN, n + ".pdf"), os.path.join(dst, n + ".pdf"))
        for code in sorted(os.listdir(MAN)):
            d = os.path.join(MAN, code)
            uip = os.path.join(ROOT, "i18n", code, "ui.json")
            if not os.path.isdir(d) or code == "img" or code.startswith("v") and code[1:2].isdigit() or not os.path.exists(uip):
                continue
            ui = json.load(io.open(uip, encoding="utf-8"))
            os.makedirs(os.path.join(dst, code))
            for n in NAMES:
                s = io.open(os.path.join(d, n + ".html"), encoding="utf-8", newline="").read()
                io.open(os.path.join(dst, code, n + ".html"), "w", encoding="utf-8", newline="").write(
                    page(s, 1, version, ui["manual_archived"], ui["manual_latest"], "../../%s/%s.html" % (code, n)))
            langs.append(code)
        if os.path.isdir(os.path.join(MAN, "img")):
            shutil.copytree(os.path.join(MAN, "img"), os.path.join(dst, "img"))
    # index.html 的版本清單：新的排前面
    p = os.path.join(ROOT, "index.html")
    s = io.open(p, encoding="utf-8", newline="").read()
    m = re.search(r"const MANUAL_VERSIONS = (\[.*?\]);", s, re.S)
    assert m, u"index.html 裡找不到 MANUAL_VERSIONS"
    lst = [x for x in json.loads(m.group(1)) if x["v"] != version] + [{"v": version, "langs": langs}]
    lst.sort(key=lambda x: [int(t) for t in re.findall(r"\d+", x["v"])], reverse=True)
    s = s[:m.start(1)] + json.dumps(lst) + s[m.end(1):]
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(dst) for f in fs)
    print("frozen: manual/v%s  %d languages  %.1f MB" % (version, len(langs), size / 1048576.0))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.stdout.write(__doc__); sys.exit(2)
    main()
