<div align="center">

# paper-survey-kit

**讓 AI agent 讀一篇論文時，先查證據撐不撐得住，再把作者「為什麼這樣做、這樣講」重建成可以報告的故事。**

兩個 Claude Code skill（paper-distill 證據審計、paper-story 敘事重建）＋ 共用的頁面產生器與檢查工具 ＋ 一篇虛構示範論文與完整跑完的成果 ＋ 雙側驗收腳本。

**繁體中文** · [English](README.en.md)

[![release](https://img.shields.io/github/v/release/WizerdBaChe/paper-survey-kit?style=flat-square)](https://github.com/WizerdBaChe/paper-survey-kit/releases/latest)
[![code: MIT](https://img.shields.io/badge/code-MIT-22863a?style=flat-square)](LICENSE)
[![docs: CC BY 4.0](https://img.shields.io/badge/docs-CC_BY_4.0-22863a?style=flat-square)](LICENSE-DOCS)
[![Claude Code skill](https://img.shields.io/badge/Claude_Code-skill-1f2328?style=flat-square)](AGENTS.md)
[![Python 3.12](https://img.shields.io/badge/python-3.12_tested-1f2328?style=flat-square)](docs/DEVELOPER.md#環境)
[![Windows 11](https://img.shields.io/badge/Windows_11-tested-1f2328?style=flat-square)](docs/DEVELOPER.md#環境)

[看範例](#一眼看懂) · [快速開始](#快速開始交給你的-agent) · [運作流程](#運作流程) · [開發者文件](docs/DEVELOPER.md) · [給 agent 的入口](AGENTS.md) · [版本紀錄](CHANGELOG.md)

<img src="docs/assets/hero.png" alt="左邊是一篇虛構論文的第一頁，標題是 Wax Delay Bridges for Timed Reagent Release in Paper Microfluidics；箭頭指向右邊這套工具產生的說明頁，畫面是偏移表，七列各寫作者說過頭的地方、原文與為什麼要緊。下方標籤指出第一列：摘要寫最長 15 分鐘，實測最大只有 612 秒。" width="960">

<sub>上圖由 <code>docs/assets/build_assets.py</code> 從示範成果直接截圖產生。示範論文是虛構的（作者、期刊、數據都是編的），圖內標籤為繁體中文。</sub>

</div>

## 它解決什麼

請 AI 幫你讀論文，常見的結果是：**摘要寫得很順，但把作者說過頭的地方也一起照抄**；或者整理出一堆重點，**卻說不出這篇為什麼要這樣設計實驗**，上台報告時被一問就倒。

這個 repo 用兩種讀法讀同一篇論文，結果放在同一個資料夾：

| | 你得到的 | 怎麼守住 |
|---|---|---|
| **① 證據審計**（paper-distill） | IMRaD 骨架、主張審計、讀圖卡、寫作手法、學習紀錄 | 倒著讀（結論→摘要→圖→前言→方法）；每句標出處 `[author]` `[verified]` `[inferred]` `[assumed]`；圖的內容從圖本身讀，不從圖說抄；判定詞只能用 provisional / leaning / hypothetical / withhold |
| **② 敘事重建**（paper-story） | 主軸、故事線、偏移表、key point、練習用說明頁、（選用）英文正式簡報 | 每一步都要寫「為什麼」，空的或重複 what 就擋下；每條偏移附原文引句，腳本逐字比對全文；key point 是能搬到別篇的邏輯，不是摘要 |

## 一眼看懂

<table>
<tr>
<td width="50%" valign="top">

**偏移表：作者說過頭的地方**<br>
<sub>每列一種徵兆、一句原文引句、一個出處；引句由腳本逐字比對論文全文</sub>

<img src="docs/assets/explainer-drift.png" alt="說明頁的偏移段落，表格列出摘要與內文數字不符、只測一種濕度卻說在各種濕度下都穩定、基準數字借自別篇文獻等偏移，每列附原文引句與頁碼" width="100%">

</td>
<td width="50%" valign="top">

**key point：可以搬走的邏輯**<br>
<sub>一句不含材料名、不含數字的口號，加上每個角色在這篇的對應與每一環的依據</sub>

<img src="docs/assets/explainer-logic.png" alt="說明頁的邏輯抽取段落，上方是一句抽象化的 key point，下方是角色對應表與邏輯鏈，每一環附依據與出處" width="100%">

</td>
</tr>
</table>

## 快速開始（交給你的 agent）

把下面這段貼給 Claude Code（或其他能讀檔、跑 Python 的 agent）：

```text
請讀 https://github.com/WizerdBaChe/paper-survey-kit/tree/v1.2.1 （固定在 tag v1.2.1，不要用 main）裡的 AGENTS.md，照它的步驟：
1. 先跑 verify/run_controls.py，把結果和 verify/controls_run.txt 對照後告訴我；
2. 列出 BUILD-SPEC §8 裡哪些路徑要對應到我的環境，等我確認；
3. 確認後把兩個 skill 和它們需要的工具裝進我的 ~/.claude。
不要改任何檢查閘的判定；有不一致就回報給我。
```

裝好之後，對一篇論文說「深讀這篇」會走證據審計，說「這篇要報」會走敘事重建。

## 運作流程

**整體流程：一篇論文，兩種讀法，同一個資料夾**（圖中名詞對應 SKILL.md 的節點 N0–N6；正式簡報只在明確要求時做）

<img src="docs/assets/pipeline.zh-TW.png" alt="流程圖：論文 PDF 經過取用與結構探針，分成 paper-distill 證據審計（IMRaD 骨架、主張審計、讀圖卡）與 paper-story 敘事重建（主軸、故事線與偏移、邏輯抽取）兩條線，都經過檢查閘 S1–S23、V1–V26、L1–L16，產出練習用說明頁與英文正式簡報" width="100%">

文字版（同一張流程）：

```mermaid
flowchart LR
  A[論文 PDF] --> B[取用與結構探針]
  B --> C[paper-distill<br/>證據審計 cards.json]
  C --> D[verify_run<br/>另一個 session 驗]
  C -- 引用判定詞 --> E[paper-story<br/>敘事重建 story.json]
  E --> F[render_story<br/>S1–S23]
  F --> G[說明頁 HTML]
  F --> H[verify_story<br/>V1–V26]
  E -. 明確要求才做 .-> I[正式簡報 PPTX<br/>空白底 L1–L16]
```

## 這版有什麼（v1.2.1）

- **修正：在 Linux 上 paper-distill 的單元測試會報錯而不是略過**（外部在 Ubuntu 24.04 冷跑時找到）：需要 Windows `cmd` 的那個 junction 測試，在沒有 `cmd` 的系統上現在會略過。
- **修正：說明頁的 S11 覆蓋檢查**遇到沒有頁碼的文字段（`"page": null`）會中斷；現在只用節號或標題判斷它有沒有被引用，不再補一個假的第 1 頁。`§16–§22`、`Figs. 2–4` 這類範圍寫法會展開成範圍內的每一節／每一張圖；不像範圍的尾巴（破折號、倒過來的 `Table 2-1`、`Fig. 12-13.5 mm` 這種小數、`14A`、`14th`、`14-fold`）只算第一個號碼。
- `verify/run_controls.py` 缺 chromium 或 Node.js 時，會印出 `MISSING DEPENDENCY: <缺什麼>`，不再和真正的缺陷一樣只印 `MISMATCH`（仍算沒通過）。

v1.2.0：

- **每篇論文宣告一種呈現形式（presentation profile）**：`story@7` 的 `presentation.profile`（`device`、`review`、`generic` 三種可用，`empirical-data` 與 `ml-pipeline` 是草稿）
  決定圖的順序、表格標籤、結果數字要附的條件與證據標籤；這篇沒有的欄位要寫進 `slots_missing[]` 並說明原因，不拿別張圖湊數。
  新檢查閘 S21–S23（對應 V24–V26）查這三件事。
- **多篇 survey 的選文頁與比較頁**：`lab_deck.py --survey` / `story_explainer.py --survey` 讀 `assets/survey.schema.json`；
  完整版簡報在封面後加「選文」頁、在最後一篇後加「比較」頁，極簡版把兩者放進講者備忘稿（L15）；比較表裡的數字必須出現在該篇的 `story.json`（L16）。
- **說明頁載體多了逐步說明區塊**：`explainer/3` 的 `walkthrough` 是一張 SVG 加每一步改圖上狀態的資料，附播放器與逐步拍照檢查；
  `tools/carriers/HOSTS.md` 寫了「把元件放進既有網站」的接口規範。頁面填滿檢查新增 `article-column`（單欄閱讀）類別；`paper-distill` 的讀圖表多了元件量測圖（發光光譜、TLM、能帶圖等）的列。
- **示範成果與配圖沒有重產**：`examples/` 的示範成果與 README 的圖片（流程圖的檢查閘範圍除外）是在 survey 頁、呈現形式與逐步說明區塊出現之前產的，所以看不到這些新功能。
- 前一版（v1.1.0）：兩種報告版型（`--venue default|lab-meeting`）、作者與推定研究群一行、人物與關聯層（讀 `rg.py`，**不在這個 repo 裡**，沒有時印「庫內無資料」）、封面不留範本殘餘（L13）。
- 更早（v1.0.0）：兩個 skill 完整公開、無模板空白底簡報、虛構示範論文與雙側驗收腳本。完整清單見 [`CHANGELOG.md`](CHANGELOG.md)。

## 你想要……就讀……

| 你想要 | 讀 |
|---|---|
| 看完整跑完長什麼樣 | [`examples/library/Placeholder2026_wax-delay-bridges/`](examples/library/Placeholder2026_wax-delay-bridges/) |
| 知道哪些規則是程式擋的、哪些靠人 | [`docs/EVIDENCE.md`](docs/EVIDENCE.md) 的 Enforcement map |
| 改造成自己的版本 | [`docs/DEVELOPER.md`](docs/DEVELOPER.md)、[`docs/BUILD-SPEC.md`](docs/BUILD-SPEC.md) |
| 讓 agent 安裝 | [`AGENTS.md`](AGENTS.md) |
| 只讀不執行的 agent 入口 | [`llms.txt`](llms.txt) 的 Read-only route |
| 方法本身 | [`paper-distill/SKILL.md`](reference-impl/skills/paper-distill/SKILL.md)、[`paper-story/SKILL.md`](reference-impl/skills/paper-story/SKILL.md) |

## 限制

- 腳本查的是「有沒有、空不空、是不是原文」；**「為什麼」寫得對不對、判定詞合不合理、key point 能不能搬走，仍要人判斷**。每條規則是程式強制或流程規則，見 [`docs/EVIDENCE.md`](docs/EVIDENCE.md) 的 Enforcement map。
- 說明頁是繁體中文，正式簡報是英文。
- 只在 Windows 11 + Python 3.12 實測；PowerPoint 版面量測（`--render`）需要 Windows + PowerPoint。
- 必要依賴：`pymupdf python-pptx pillow lxml jsonschema playwright matplotlib pytest` 加 `python -m playwright install chromium`，另需 Node.js（逐步說明區塊的資料檢查）；少了 `jsonschema`、`playwright` 或 `node`，驗收控制會明確失敗（見 [`verify/fresh_clone_run.txt`](verify/fresh_clone_run.txt)）。只有 PowerPoint 是選用，沒有時那幾個案例印 SKIP。
- PyMuPDF 是 AGPL-3.0（或商業授權）。
- 更多限制與人工驗收清單：[`docs/DEVELOPER.md`](docs/DEVELOPER.md#限制)。

## 作者

巴哲 BaChe · [GitHub](https://github.com/WizerdBaChe) · [網站](https://wizerdbache.com/) · [YouTube](https://www.youtube.com/@wizerdbache) · [Threads](https://www.threads.com/@wizerd.bache)

## 授權

程式碼 [MIT](LICENSE)；文件、示範論文與圖片 [CC BY 4.0](LICENSE-DOCS)；第三方材料見 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
