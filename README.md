# CRCL-Bell

CRCL-Bell 紅外線非接觸式眼控叫人鈴的**網站**：
**https://cychiang-ntpu.github.io/CRCL-Bell/**

讓無法說話、無法動手的漸凍人病友，夜裡用「看」就能叫人。由社團法人中華民國運動神經元疾病病友協會（漸凍人協會）贊助、國立臺北大學通訊工程學系 SMSPL 實驗室研發。

這個 repo 只有網站，給開發者的說明：

- **網站**：`index.html`（GitHub Pages，main 分支根目錄）。中文是原文，寫在 `index.html`；其餘十一種語言是同樣十頁的完整翻譯，原稿在 `i18n/<語言>/`，網站載入的是 `lang/<語言>.js`。
- **說明書**：`manual/` 底下是獨立版（Raspberry Pi 4）的《快速開始》與《簡易使用手冊》，各有手機網頁版（.html，單一檔案、圖都包在裡面）與 A4 的 PDF。它們由私有 repo 的 `docs/user/` 用 `tools/report/make_pdf.py` 產生後複製過來，**不要在這裡直接改**。
- **安裝檔不在這裡**：Windows 版的安裝檔與程式的自動更新都在 [cychiang-ntpu/calling_bell-releases](https://github.com/cychiang-ntpu/calling_bell-releases) 的 Releases；首頁的下載按鈕用 JavaScript 讀那邊的 API 顯示最新版本。那個 repo 的名字**不能改**，已安裝的程式靠它找新版。
- **網站的「版本紀錄」是手寫的**（`index.html` 的 changelog 一節）：每版發布後補一列，只寫使用者看得到的變化。
- 舊網址 `https://cychiang-ntpu.github.io/calling_bell-releases/` 會自動轉到這裡。

聯絡：江振宇 副教授 cychiang@mail.ntpu.edu.tw

## 維護

- `index.html`：中文完整版，一次顯示一頁（上方導覽列、☰ 清單、上一頁／下一頁），和說明書網頁版同一套做法；頁面就是裡面的 `<section class="page">`，清單、首頁卡片與頁尾連結都由它們自動產生。
- **其他語言**：改了 `index.html` 的中文之後，執行 `python tools/lang.py extract` 更新原文，再 `python tools/lang.py check`，它會列出哪幾頁的翻譯過期了。把那幾頁的 `i18n/<語言>/<頁>.html` 照新的中文改好（HTML 骨架要和中文一樣），`check` 沒有錯誤後執行 `python tools/lang.py accept` 與 `python tools/lang.py build`。`lang/*.js` 是產生出來的，不要直接改。翻譯都沒有經過母語者審閱。團隊成員的姓名保留中文原名，括號裡是漢語拼音的讀音，不是本人確認過的拼法。
- `manual/`：說明書。更新時執行 `python tools/sync_manual.py`，它會從主 repo 的 `docs/user/` 複製網頁版與 PDF，並加上「回 CRCL-Bell 網站」的連結。
  - **其他語言的說明書**在 `manual/<語言>/`（網頁版與 PDF），來源是主 repo 的 `docs/user/i18n/<語言>/`，同一個指令一起複製；網頁版共用 `manual/img/` 的圖（圖仍是中文畫面）。複製之後要再跑一次 `python tools/lang.py build`，網站才知道那個語言有說明書可連。
  - **各版本的存檔**在 `manual/v<版本>/`，凍結之後不再改。`manual/` 永遠是最新版；每次發新版、說明書同步好之後，執行 `python tools/freeze_manual.py <版本>` 存一份（中文的網頁版與 PDF、各語言的網頁版；各語言的 PDF 不存，太大）。「怎麼用」那一頁最後的「其他版本的說明書」讀 `index.html` 的 `MANUAL_VERSIONS`，那一行由這支工具改。舊版的說明書不要因為新版改了就跟著改，使用者的機器不一定更新了。
- **網站的版本資訊**：`index.html`「現況與聲明」那一頁的〈網站更新紀錄〉（`id="sitelog"`）是手寫的。網站內容有實質修改時，在那張表最上面加一列（同一天就補在當天那一列），再執行 `python tools/stamp.py`，它會把每一頁最下方的「網站最後更新」日期與軟體版本對齊那張表與〈版本紀錄〉的第一列。錯字與排版的小修不必記。
