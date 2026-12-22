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

<img src="docs/assets/hero.png" alt="左邊是一篇虛構論文的第一頁，標題是 Wax Delay Bridges for Timed Reagent Release in Paper Microfluidics；箭頭指向右邊這套工具產生的說明頁，畫面是偏移表的前兩列，每列寫出在哪裡、哪一種、偏離了什麼、為什麼要緊。下方標籤指出第一列：摘要寫最長 15 分鐘，實測最大只有 612 秒。" width="960">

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
<sub>每列寫明在哪裡、哪一種徵兆、偏離了什麼、為什麼要緊；原文引句存在 <code>story.json</code>，由腳本逐字比對論文全文</sub>

<img src="docs/assets/explainer-drift.png" alt="說明頁的偏移表，欄位是位置、種類、偏離了什麼、為什麼要緊；看得到的四列是最長延遲寫過頭、只測一種濕度卻說各種濕度都穩定、1.8 倍寫成加倍、機制只有形狀像的證據" width="100%">

</td>
<td width="50%" valign="top">

**邏輯鏈：key point 為什麼站得住**<br>
<sub>可以搬走的邏輯拆成一步一步，每一步附依據、限制與出處</sub>

<img src="docs/assets/explainer-logic.png" alt="說明頁的邏輯鏈段落，key point 拆成四步，每一步寫做了什麼、為什麼成立、限制在哪裡，並附頁碼；左側是章節列表，右側是本節重點" width="100%">

</td>
</tr>
<tr>
<td width="50%" valign="top">

**多篇比較：沒深讀的不會混進來**<br>
<sub>只看過簡報的論文標 `*`；量的東西不同就寫「不同量」，不並排數字</sub>

<img src="docs/assets/survey-comparison.png" alt="多篇比較頁的總表，三篇虛構論文比較多加了什麼、延遲與延遲變異；其中兩篇標星號，下方說明它們只根據簡報整理、沒有深讀，有一格寫不同量" width="100%">

</td>
<td width="50%" valign="top">

**逐步說明：同一張圖一步一步走**<br>
<sub>說明頁可以放的互動區塊；這張是頁面產生器自己的範例頁</sub>

<img src="docs/assets/walkthrough.png" alt="說明頁裡的逐步說明區塊，一張有內容檔、檢查、關卡、成品四格的流程圖停在第一步，下方有上一步、播放、下一步按鈕與這一步的說明" width="100%">

</td>
</tr>
</table>

## 快速開始（交給你的 agent）

把下面這段貼給 Claude Code（或其他能讀檔、跑 Python 的 agent）：

```text
請讀 https://github.com/WizerdBaChe/paper-survey-kit/tree/v1.3.0 （固定在 tag v1.3.0，不要用 main）裡的 AGENTS.md，照它的步驟：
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

## 這版有什麼（v1.3.0）

- **說明頁換了新外觀。** 預設是宣紙底的文章版：左邊章節、右邊本節速查、中間固定閱讀寬度。想要原本的樣子，把 `tools/carriers/html-explainer/look.json` 的 `look` 改成 `plain`，之後新產的頁面就是舊外觀；已經產過的頁面會沿用自己的外觀，用 `build.py build --look plain` 換。
- **多篇比較可以收「只看過別人簡報」的論文。** `survey@2` 的 `slide_sources` 收這種論文，說明頁標 `*` 並寫明沒有深讀，正式簡報直接拒收。
  新的 `deck_extract.py` 把別人的簡報讀成每頁的文字與表格（含 PowerPoint 包起來的表格與公式），你或 agent 再照它寫成這種論文的清單 `papers.json`。寫好的樣子看 [`examples/survey-demo/`](examples/survey-demo/)。
- **一篇一頁的簡報放得下更多圖。** 超過三格時，前三格留在上方，其餘疊在右側，表格縮窄讓位；三格以內版面不變。
- **詞彙可以引用外部詞庫**（`explainer/4` 的 `ref`）。詞庫讀取器**不在這個 repo 裡**：一般詞彙照常產頁，用到 `ref` 會明確報錯。
- **修正：** 表格的短欄不再被擠成一字一行；簡報表格切句不再斷在 `Fig.`、`ca.` 或括號裡；`van der Waals` 這類兩個字以上的姓氏不再只剩最後一個字；頁面填滿檢查會警告被長標題擠成直條的文字。
- **示範成果與配圖全部用這版重產。** 示範簡報也第一次用 PowerPoint 實際量過版面，量出一格文字超出框，已經修好。

前一版（v1.2.x）：每篇論文宣告一種呈現形式（`story@7`，檢查閘 S21–S23）、多篇 survey 的選文頁與比較頁（L15、L16）、說明頁的逐步說明區塊（`explainer/3`）；v1.2.1 沒有單獨發布，它修的 Linux 測試與 S11 覆蓋檢查隨 v1.3.0 一起出來。
更早：兩種報告版型與人物關聯層（v1.1.0，關聯層要讀的 `rg.py` **不在這個 repo 裡**）、首次公開（v1.0.0）。完整清單見 [`CHANGELOG.md`](CHANGELOG.md)。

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
