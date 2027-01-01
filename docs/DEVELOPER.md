# 開發者說明（DEVELOPER）

給要安裝、改造或重建這套工具的人。要給 agent 執行的契約在 [`docs/BUILD-SPEC.md`](BUILD-SPEC.md)（英文），
量測與「哪些規則由程式強制」在 [`docs/EVIDENCE.md`](EVIDENCE.md)。

## 結構樹

```
paper-survey-kit/
├── README.md / README.en.md       宣傳頁（中文為主、英文鏡像）
├── AGENTS.md / llms.txt           給 agent：事實區在前，安裝步驟在後；llms.txt 是機器索引
├── docs/
│   ├── BUILD-SPEC.md              契約（英文）：讀法、故事、資料夾、檢查閘、驗收 K1–K9、環境調整、宣告修改
│   ├── EVIDENCE.md                實測數字、規則來源、強制對照表（Enforcement map）、不宣稱的事
│   ├── DEVELOPER.md               本檔
│   └── assets/                    README 圖片 + build_assets.py（重產所有圖）+ src/（圖的原始頁）
├── reference-impl/                原始碼的位元組副本（佈局同 ~/.claude，相對路徑可解析）
│   ├── skills/paper-distill/      證據審計：ingest、probe、glossary、crop、units、verify_run、library
│   ├── skills/paper-story/        敘事重建：render_story（S1–S23）、story_explainer、verify_story（V1–V26）、lab_deck（L1–L16，--venue default|lab-meeting，--survey）、survey（survey.json 讀取，說明頁與簡報共用）、deck_extract（把別人的簡報讀成每頁欄位）、relations（人物與關聯，讀 rg.py；沒有就印「庫內無資料」）、lab_base；story@7 的呈現形式登錄表在 references/presentation-profiles.md
│   ├── tools/carriers/            內容檔 → 蓋章的 HTML / PPTX（html-explainer、pptx-explainer）；explainer/3 的逐步說明區塊（common/walkthrough.py + vendor/step-player/）；explainer/4 的詞庫引用（common/termref.py，讀取器沒有出貨）；look.json 決定說明頁外觀；HOSTS.md 網站端接口規範
│   ├── tools/page-fill-gate/      量頁面填滿度
│   ├── tools/blank-space-gauge/   只有 layouts.json（填滿檢查的固定畫布類別讀它）
│   ├── tools/pptx-render/         pptx_render.py：lab_deck 量完版面後怎麼結束 PowerPoint
│   ├── references/writing-norms/  自我對帳清單（self-consistency.md）與主張觸及範圍（claim-reach.md）；寫下來的做法，沒有程式強制
│   └── hooks/_lib/                roots.py / tree.py / hosts.py：機器根目錄；page_browser.py：頁面檢查與截圖開哪個瀏覽器
├── examples/
│   ├── fictional-paper/           make_paper.py → 虛構論文 paper.pdf（含刻意的證據缺口）
│   ├── library/Placeholder2026_wax-delay-bridges/   在虛構論文上完整跑一次的成果
│   └── survey-demo/               虛構的三篇比較：survey.json、papers.json（只看過簡報的兩篇）→ survey-explainer.html
└── verify/                        run_controls.py（雙側驗收）、host.toml、紀錄檔、未出貨路徑清單
```

## 元件圖

```mermaid
flowchart LR
  PDF[論文 PDF / 純文字 / JATS] --> ING[ingest.py<br/>文字層・頁圖・圖說・章節]
  ING --> PRB[probe / glossary / crop_all / units]
  PRB --> CARDS[cards.json<br/>模型撰寫]
  CARDS --> VR[verify_run.py<br/>V1–V13]
  CARDS --> STORY[story.json<br/>模型撰寫]
  STORY --> RS[render_story.py<br/>S1–S23]
  RS --> SE[story_explainer.py] --> CB[tools/carriers/build.py<br/>html-explainer] --> HTML[paper-explainer.html]
  RS --> VS[verify_story.py<br/>V1–V26，另一個 session 跑]
  STORY -. 明確要求才做 .-> LD[lab_deck.py<br/>L1–L16，空白底 4:3] --> PPTX[lab-deck.pptx]
  CB --> FG[page-fill-gate]
```

## 工作流程圖

```mermaid
sequenceDiagram
  participant U as 使用者
  participant A as Agent（作者 session）
  participant S as 腳本
  participant R as 另一個 session（驗證）
  U->>A: 「深讀這篇」或「這篇要報」
  A->>S: ingest + probe + crop
  A->>A: 寫 cards.json（每句標出處、判定詞校準）
  A->>S: verify_run.py
  A->>A: 寫 story.json（每一步附為什麼、偏移附原文）
  A->>S: render_story.py（先寫出頁面，再跑檢查閘）
  S-->>A: S1–S23 結果，有 FAIL 就退回修內容
  R->>S: verify_story.py（作者不能自己驗）
  U->>A: （選用）「正式簡報」
  A->>S: lab_deck.py --base blank
```

## 模組對照

| 你想改的事 | 改這裡 |
|---|---|
| 讀論文的方法（倒著讀、出處標籤、判定詞） | `reference-impl/skills/paper-distill/SKILL.md` 與 `references/` |
| 交出前的自我對帳（七類問題、誰來讀、怎麼記） | `reference-impl/references/writing-norms/self-consistency.md`（`claim-audit.md`、`talk-conventions.md` 指向它） |
| 主軸、故事線、偏移的十種徵兆、key point | `reference-impl/skills/paper-story/SKILL.md` 與 `references/` |
| 說明頁的版面 | `reference-impl/tools/carriers/html-explainer/`（改載體，所有產出一起變；不要手改 HTML） |
| 說明頁的外觀（文章版／原本的樣子） | `reference-impl/tools/carriers/html-explainer/look.json`；單次用 `build.py build --look plain`；原地重建會沿用舊頁記錄的外觀 |
| 收進只看過簡報的論文 | `scripts/deck_extract.py` 把簡報讀成 `deck-extract@1`，照它寫成 `papers.json`（沒有自動轉換），再由 `survey.json` 的 `slide_sources` 指過去（`survey@2`）；寫好的樣子在 `examples/survey-demo/` |
| 正式簡報的版面規則 | `reference-impl/skills/paper-story/scripts/lab_deck.py`、`references/formal-deck.md` |
| 另一種論文（綜述、資料型）怎麼排圖與表 | `reference-impl/skills/paper-story/references/presentation-profiles.md`（呈現形式登錄表：`device`、`review`、`generic` 是 live；`empirical-data`、`ml-pipeline` 是草稿，第一次真跑才算校準） |
| 多篇 survey 的選文頁與比較頁 | `reference-impl/skills/paper-story/assets/survey.schema.json`、`scripts/survey.py`、`references/formal-deck.md` §7 |
| 說明頁放逐步說明（一張圖、每步改狀態） | `reference-impl/tools/carriers/README.md`（`explainer/3`）、`tools/carriers/HOSTS.md`（放進既有網站的接口） |
| 換成自己實驗室的投影片模板 | 放兩份只有標題頁的 deck 到 `<PAPER_HOME>/_templates/`，改用 `--base template` |
| 資料夾放哪裡 | 環境變數 `PAPER_DISTILL_HOME`；機器根目錄看 `verify/host.toml` |

## 環境

- Windows 11、Python 3.12.7（實測環境）。其他 OS 未實測。
- 套件：`pymupdf python-pptx pillow lxml jsonschema playwright matplotlib pytest`，再跑 `python -m playwright install chromium`。
- 頁面量測與截圖優先用電腦裡已裝的 Google Chrome，開不起來才用 Playwright 內附的 Chromium（仍要安裝，作為後備）；兩者量到的尺寸可能不同。
- 逐步說明區塊（`explainer/3` `walkthrough`）的資料檢查要用 Node.js（`node` 在 PATH 上）；沒有時 `build.py` 對含這種區塊的內容檔回報 `walkthrough: node is needed to check walkthrough data (the player model runs in node); install Node.js`（`common/walkthrough.py` 的原文）並停止，不蓋章。
- `HK_HOST_TOML` 指向 `verify/host.toml`（或複製到 `~/.claude/adapt/host.toml`）；`PAPER_DISTILL_HOME` 指向論文庫。
- `lab_deck.py --render`（用 PowerPoint 量版面，L10）需要 Windows + PowerPoint；不加 `--render` 也能產簡報。

## 怎麼驗證

```powershell
python -X utf8 verify/run_controls.py <一個新的空資料夾>
```

每一行都印出兩個值（正確版 vs 故意弄壞的版本），結尾必須是 `-> ok`。這次發版的實際輸出在
[`verify/controls_run.txt`](../verify/controls_run.txt)，從乾淨 clone 跑的紀錄在 `verify/fresh_clone_run.txt`。

## 刻意的設計

- **兩種產物不互轉。** 說明頁（class A）是給自己練習、複習用，正式簡報（class B）是給聽眾的英文投影片；
  兩者各自從 `story.json` 產生，不會把一個轉成另一個。
- **作者不驗自己。** `verify_run.py`、`verify_story.py` 設計成由另一個 session 跑。
- **檢查閘只判它判得了的事。** 判不了的（例如文字層缺字）降為 WARN 並寫出原因，不擋下來。
  所以「引句在文字層找不到」在 verify_run 是 WARN，在 render_story 的 S10（偏移引句）是 FAIL。
- **每個檢查閘都雙側校準。** 有一個必須通過的正確輸入、一個必須失敗的壞輸入（selftest）。
- **正式簡報預設空白底。** 不附任何團體的模板；有模板的人自己放進 `_templates/`。
- **示範論文是虛構的。** 避免重製有版權的論文；它故意埋了四個證據缺口，讓審計有東西可抓。

## 限制

- 「為什麼」寫得對不對、判定詞給得合不合理、key point 能不能搬到別篇，都是人判斷，腳本只查「有沒有、是不是空的、是不是在重複 what」。
  每條規則是程式強制還是流程規則，看 [`docs/EVIDENCE.md`](EVIDENCE.md) 的 Enforcement map。
- 說明頁與 class-A 輸出是繁體中文；投影片是英文。
- 只在 Windows 實測；字型不同時頁面量測數字可能略有差異。
- PyMuPDF 是 AGPL-3.0（或商業授權），散布你做的東西前要確認授權相容。
- **依賴與乾淨環境的實測**（[`verify/fresh_clone_run.txt`](../verify/fresh_clone_run.txt)）：從乾淨 clone、HOME 指到空資料夾，
  擋掉 PowerPoint（pywin32）後 13 of 13 ok（v1.4.0）；沒有安裝 Google Chrome（模擬）時 13 of 13 ok（v1.4.0）；擋掉 `jsonschema`（v1.2.0 重跑：K1、K2、K3 失敗）或 `playwright`（K2、K3、K4 失敗）時控制項會明確失敗而不是通過，
  所以這兩個是必要依賴，PowerPoint 和 Google Chrome 是選用。v1.2.0 加了第三個必要依賴 Node.js：把 `node` 從 PATH 拿掉後，乾淨 clone 的 K3 明確失敗（v1.4.0 為 12 of 13，其餘十二項 ok；`build.py selftest` 自己印出 `walkthrough: node is needed ...; install Node.js`），依賴齊全與擋掉 PowerPoint 各為 10 of 10。在有裝 PowerPoint 的機器上把 USERPROFILE 指到空資料夾時，K2 的 PowerPoint 案例
  曾有一次無法開檔、整個 selftest 中斷（9 of 10），原因沒有查清，之後在同樣條件下沒有重現（run 5 為 10 of 10）。
  修正後，PowerPoint 開檔失敗之類的 COM 錯誤一律讓那幾個案例印 SKIP，不再讓 selftest 中斷。
- **關聯層需要 research graph，這個 repo 沒有附。** `relations.py` 透過 `rg.py --json paper|relate` 讀人物、研究群與論文關聯；
  找不到 `rg.py`（或設 `PAPER_STORY_RG=off`）時回報 `unavailable`，說明頁的「人物與關聯」與完整版簡報的關聯頁照常出現，
  內容是「庫內無資料」加原因，作者群那一行也不會編造。要啟用就提供自己的 `rg.py`，回答同樣兩個 JSON 查詢。示範成果的關聯頁就是這個狀態。
- **詞庫引用需要讀取器，這個 repo 沒有附。** `explainer/4` 的詞彙可以寫 `ref` 指到外部詞庫；沒有讀取器時一般詞彙照常產頁（印一行 INFO），有 `ref` 的那一列會停下來並說缺什麼。
- **`--venue lab-meeting` 是極簡的一頁式版型，哪個場合要用它由你決定**（原作者只用在自己的實驗室例會）；單篇簡報在這個版型下只是少了關聯頁，
  還沒有為它定義更小的版型。五個 L13 封面殘餘的自測控制需要範本封面，空白底沒有範本，所以印 SKIP（不是通過，也不是失敗）。
- 文件裡的 `<PAPER_HOME>`、`<NOTES_VAULT>`、AssetVault、Retort & Rove 是原作者環境的名稱，只說明規則從哪來，不是依賴。

## 人工驗收

### A 必驗

1. 打開 `examples/library/Placeholder2026_wax-delay-bridges/paper-explainer.html`：首屏看得出這篇論文在做什麼、key point 是什麼。
2. 說明頁的偏移表：「摘要寫最長 15 分鐘、內文最大 612 秒」這個缺口有被列出，每一列都寫明在哪裡、為什麼要緊（原文引句在 `story.json` 的 `drift[].quote`）。
3. 用 PowerPoint 打開 `lab-deck.pptx`：白底、沒有任何團體標誌或人名，標題不換行、沒有文字超出框；第 4 頁關聯頁寫的是「沒有資料」。
4. 在乾淨 clone 跑 `verify/run_controls.py`，每行都是 `-> ok`。
5. 照 AGENTS.md 的安裝表裝到另一台機器的 `~/.claude`，對一篇自己的論文說「深讀這篇」，確認 skill 會被叫起來。

### B 體驗

0. 說明頁的新外觀（宣紙底文章版）讀起來舒不舒服；想比較舊外觀，用 `build.py build --look plain` 重建示範頁（只改 `look.json` 不會動到已經產過的頁面）。
1. 說明頁在手機寬度下仍是單欄可讀。
2. 滑過術語時有說明卡。
3. 正式簡報的講稿（備忘稿）讀起來像在講話，不像在念摘要。
4. 對示範 run 分別用 `--venue default` 與 `--venue lab-meeting` 產單篇簡報：前者在 Key points 後多一頁關聯頁，後者沒有；
   沒有 research graph 時，關聯頁只寫「庫內無資料」和原因。十篇一頁（`--format onepage`）的差別更大：`default` 每頁有 Key point 條與一張關聯投影片，
   `lab-meeting` 沒有，口號與邏輯鏈轉折在備忘稿；兩者的期刊標籤旁都有作者一行。

## 重產 README 圖片

```powershell
python -X utf8 docs/assets/build_assets.py
```

它從 `docs/assets/src/*.html`、示範成果的 `paper-explainer.html` 與 `source/pages/p001.png`、`examples/survey-demo/survey-explainer.html`，
以及當場用 `build.py` 產的載體範例頁截圖，產生 `docs/assets/` 裡所有 PNG（因此也需要 Node.js）。圖內標籤是繁體中文（社群卡為英文）。不要手改圖片。

流程圖（`src/pipeline.html`）的線條由具名錨點算出、只走水平與垂直，箭頭尖端落在框邊。頁面自己量每條線
（`window.__edgeCheck`）；腳本截圖前先載入故意縮短一條線的壞樣本（`#control-short`，必須報錯），
再載入正式圖（必須 0 個問題），任一邊不對就停止、不出圖。

`src/*.html` 是固定尺寸的截圖畫布（流程圖 1600×840、封面 1600×800、社群卡 1280×640），不是給人用瀏覽器開的網頁；
頁面填滿度檢查（page-fill-gate）量的是「頁面有沒有用滿瀏覽器寬度」，套在它們身上不適用。讀者看到的是嵌進 README 的 PNG。它們仍宣告已註冊的頁面類別（`diagram`／`showcase`），
避免被當成未知類別，請不要刪掉這個屬性。
