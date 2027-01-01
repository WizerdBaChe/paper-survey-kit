# 證據（EVIDENCE）

這份說明這次發版實際量了什麼、每條方法規則從哪來、哪些由程式強制、哪些不宣稱。
行號以 v1.4.0 的 `reference-impl/` 為準，每次發版重新核對（v1.4.0 用 relines 從 v1.3.0 重新對映，13 個行號移動、0 個遺失）。

## 實測（v1.4.0）

環境：Windows 11、Python 3.12.7、PyMuPDF 1.26.7、python-pptx 1.0.2、playwright 1.62.0、jsonschema 4.26.0、pytest 9.1.1、node v24.22.1；
頁面檢查與截圖用安裝的 Google Chrome 159.0.8154.113，沒有時用 Playwright 內附的 Chromium 151.0.7922.34。

**驗收控制（`verify/controls_run.txt`）：13 of 13 ok。** 每一行印出正確版與突變版兩個值：

| id | 正確版 | 突變版 |
|---|---|---|
| K1–K5a | 五個 selftest 都 exit 0（各自內含必須失敗的壞輸入）；K2 的 `lab_deck.py --selftest` 含場館版型、作者群一行、關聯頁與 L14 的雙側控制（極簡版沒有 Key point 條與關聯頁、完整版有；L14 對乾淨簡報 PASS、對印了口號的極簡頁與缺關聯頁的完整版 WARN），v1.2.0 多了 survey 頁（`survey-gate-two-sided`：L15 對乾淨 PASS、對缺頁的完整版與帶頁的極簡版 WARN；`survey-numbers-two-sided`：L16），其中 5 個 L13 範本封面控制印 SKIP；K3 的 `build.py selftest` 多了逐步說明區塊的壞輸入（引用圖上不存在的 id、不可達的步驟、非 SVG 圖等）與圖檔變動 → stale 的控制，需要 Node.js | — |
| K5b | paper-distill 單元測試 51 passed | — |
| K5c、K5d | `survey.py`、`deck_extract.py` 的自測 exit 0（各自內含必須被拒收或必須讀不到的壞輸入） | — |
| K6 | verify_run：V2 PASS，0 FAIL | 結論引句加上捏造字 → V2 WARN「not found verbatim」 |
| K7a | verify_story exit 0，V2 無 FAIL | 清空 `axis.entry_point.why` → exit 2，V2 FAIL |
| K7b | verify_story V11 無 FAIL | 偏移第 1 列引句加字 → exit 2，V11 FAIL |
| K8 | 示範論文文字層 sha256 `47a2aa796d1f7327` | 重新產生 → 同一個值 |
| K9 | 多篇比較示範：重產的內容檔和出貨的一模一樣，沒有 WARN | 比較表一個數字改成來源沒有的 77 → WARN INV-S3 點名那個數字 |

K6 的突變在第一次寫錯欄位（cards.json 沒有叫 `quote` 的欄位），控制項當場判 MISMATCH，改成 V2 真正比對的
`paper_says.conclusion_quote` 後才通過。這次失敗沒有被吞掉，就是控制項本身會報錯的證據。

**示範成果（`examples/library/Placeholder2026_wax-delay-bridges/`）**：v1.4.0 沒有重產，以下是 v1.3.0 的紀錄。說明頁、檢查閘紀錄與簡報在 v1.3.0 重產；審計內容（`cards.json`）與故事內容（`story.json`）仍是 v1.0.x 寫的，只有一格簡報文字改短（見下）：

- `verify_run.py`：VERIFY PASS，0 FAIL、0 WARN；學習紀錄 67 個出處標籤、13 個詞彙。
- `render_story.py`：RESULT PASS，0 FAIL、0 WARN（`story-gates.txt`）。重點數字：主軸 5 項、故事線 7 段、邏輯鏈 4 環；
  19 句引句逐字找到；11 / 11 章節圖表被引用；十種偏移徵兆中 5 種找到（7 列）、5 種宣告 none；key point 5 個角色全部綁定。
- `verify_story.py`：VERIFY PASS，0 FAIL；why-density 33。
- `lab_deck.py --base blank --render`：18 張投影片（v1.0.x 是 17 張，多了一頁關聯頁，內容是「沒有資料」），L1–L11、L14 PASS，L13、L15 SKIP（空白底沒有範本、沒有給 survey）。
  L10（用 PowerPoint 實際量版面）是第一次在示範簡報上跑：第 6 頁一格文字超出框 0.1 吋，判 FAIL；把那一格從「Repeatable delay set by length」改成「Delay set by length」後 PASS。
- `story_explainer.py --survey`（`examples/survey-demo/`）：build PASS，比較表的每個數字都在來源裡；一格量的是另一種量，頁面印「不同量」。
- 圖說檢查：控制組 ok，5 個圖說全部通過；裁圖 4 張 PASS，Table 1 是純文字表格，沒有可裁的圖（crop 記為 ERROR，屬預期）。
- 示範論文刻意埋的四個缺口，審計都抓到：摘要「最長 15 分鐘」vs 實測最大 612 秒；「各種濕度都穩定」只測 23 °C／45 % RH；
  糖障壁比較借自作者自己的舊文；兩步驟檢測 n = 3（摘要寫 doubles，實為 1.8 倍）。另外抓到一個沒刻意埋的：
  L² 擬合只有 5 個平均值，兩端點推得的指數約 1.66 而非 2（re-derived）。

## 規則來源（origin records）

這些規則不是一次寫成的，而是原作者在自己的論文庫上反覆跑、出錯後補上。來源紀錄留在各檔案的出處行（provenance line）裡，日期與 lesson id 保留：

- **偏移引句要逐字比對（S10）**：早期版本的偏移表把轉述當成引句，上台被問到原文時對不上。
- **圖的內容從圖本身讀**：一次讀圖只看圖說，把圖說的「趨勢」寫成圖上看得到的結果；`crop.py` 的壞樣本 `crop-gate-bad_tran2018-F6.png` 就是那次裁錯的圖。
- **圖說檢查的控制組**：`caption-check_tran2018-F4.json` 是一段 160 字被截斷的圖說（必須 FAIL）與完整圖說（必須 PASS）。
- **key point 必須是抽象邏輯（S15/S16）**：兩次在主軸還沒做完就抽 key point，結果寫成摘要；所以 N3 排在主軸之後。
- **正式簡報的版面規則（L1–L16）**：L1–L12 從投影片實際在 PowerPoint 裡的量測歸納（標題換行、文字溢出框、頁尾區）；
  L13（封面不留範本殘餘）來自一次範本標誌隨簡報送出的事故；L14（場館版型）來自 2026-11-18 的使用者裁決（一個場合用極簡版、其他場合用完整版）；
  L15、L16（survey 選文頁與比較頁、比較數字必須出現在該篇的 story.json）與 S21–S23（結果數字附條件、作者形容詞要有數字、呈現形式的欄位要有圖或宣告缺席）來自 2026-12-07 的使用者裁決與設計紀錄。

## 強制對照表（Enforcement map）

「程式強制」= 違反時腳本判 FAIL 或 WARN；「流程規則」= 寫在方法文件裡，靠作者與讀者遵守，腳本不判。

| 規則（文件出處） | 強制方式 | 位置 |
|---|---|---|
| story.json 符合 schema | 程式強制（FAIL） | `reference-impl/skills/paper-story/scripts/render_story.py:216`（S1）；`verify_story.py:192`（V1） |
| 每一步都有「為什麼」，且不是重複 what（paper-story SKILL.md） | 程式強制（FAIL） | `render_story.py:231`（S2）；`verify_story.py:211`（V2） |
| 主軸、故事線、邏輯鏈、偏移每項附出處 | 程式強制（FAIL） | `render_story.py:256`（S3） |
| 偏移的每列引句逐字出現在 `source/paper.txt` | 程式強制（FAIL） | `render_story.py:1002`（S10）；`verify_story.py:312` 轉成 V11 |
| 每個章節、圖、表都被引用或列入 skipped 並附理由 | 程式強制（FAIL） | `render_story.py:1066`（S11） |
| 每個探針異常都被分類 | 程式強制 | `render_story.py:1116`（S12） |
| 十種偏移徵兆逐一宣告 found / none | 程式強制 | `render_story.py:1184`（S13） |
| key point 的每個角色都綁定到這篇的對應物 | 程式強制（FAIL） | `render_story.py:553`（S15） |
| key point 不含數字與單位 | 程式強制（WARN） | `verify_story.py:263`（V5） |
| 說明頁版面不溢出、頁面填滿度 | 程式強制 | `render_story.py:1696`（S7）、`render_story.py:1737`（S7b）；`reference-impl/tools/page-fill-gate/` |
| cards.json 符合 schema，出處標籤只能是 author / verified / inferred / assumed | 程式強制（FAIL） | `reference-impl/skills/paper-distill/assets/cards.schema.json:122`；`paper-distill/scripts/verify_run.py:203`（V1） |
| 判定詞只能是 provisional / leaning / hypothetical / withhold | 程式強制（schema enum） | `cards.schema.json:143` |
| 審計引句逐字出現在文字層 | 程式強制（WARN，文字層可能不完整） | `verify_run.py:240`（V2） |
| 頁碼出處不超過論文頁數；§ 出處必須是 structure.json 的章節 | 程式強制（FAIL） | `verify_run.py:105`、`verify_run.py:150`（V3） |
| 學習紀錄至少 15 個出處標籤 | 程式強制（WARN） | `verify_run.py:270`（V6） |
| 裁圖不得裁壞（已知壞樣本必須被擋） | 程式強制（雙側） | `paper-distill/scripts/crop.py:98`、`crop.py:102` |
| 圖說截斷檢查 | 程式強制（雙側） | `paper-distill/scripts/ingest.py:237` |
| 投影片 4:3、全英文、最後一頁是 Thanks | 程式強制（FAIL） | `paper-story/scripts/lab_deck.py:1367`（L1）、`lab_deck.py:1369`（L2）、`lab_deck.py:1386`（L4） |
| Result 數字附呈現形式規定的條件、Conclusion 的作者形容詞附數字、每個呈現形式欄位有圖或宣告缺席（`story@7`） | 程式強制（WARN） | `render_story.py:345`（S21）、`:386`（S22）、`:407`（S23）；`verify_story.py` 轉成 V24–V26 |
| survey 選文頁與比較頁依場館版型出現（完整版有、極簡版放備忘稿） | 程式強制（WARN） | `lab_deck.py:1428`（`survey_gate`，L15） |
| 比較表的數字出現在該篇的 story.json | 程式強制（WARN） | `lab_deck.py:1416`（`survey_numbers_gate`，L16） |
| 投影片文字不超出框、標題一行（PowerPoint 量測） | 程式強制（需 `--render`） | `lab_deck.py:1584`（L10） |
| 倒著讀（結論→摘要→圖→前言→方法） | 流程規則 | `paper-distill/SKILL.md` |
| 圖的內容從圖本身讀，不從圖說抄 | 流程規則（裁圖品質由 crop gate 擋，讀法本身不判） | `paper-distill/references/` |
| 自建基準標 self-eval；只有正面實驗時機制主張最多到 hypothetical | 流程規則 | `paper-distill/references/claim-audit.md` |
| 判定詞給得合不合理 | 流程規則（讀者判斷） | — |
| 「為什麼」寫得對不對、key point 能不能搬到別篇 | 流程規則（讀者判斷） | `paper-story/references/logic-extraction.md` |
| 作者不驗自己（verify 由另一個 session 跑） | 流程規則 | 兩個 SKILL.md |
| 說明頁與正式簡報不互轉 | 流程規則 | `paper-story/SKILL.md` |
| 自我對帳：由沒寫的讀者查數字、圖、引用彼此與原始出處是否對得上（七類） | 流程規則（沒有程式強制） | `reference-impl/references/writing-norms/self-consistency.md` |
| 深讀到 `full`、或要用這篇的數字時問第 1、2、4 類；上台簡報交出前對一遍 | 流程規則 | `paper-distill/references/claim-audit.md`、`paper-story/references/talk-conventions.md` |
| 主張觸及的範圍要各有支持、限制與缺陷分開寫 | 流程規則（`cards.json` 的 `reach[]` 只限定可填的值） | `reference-impl/references/writing-norms/claim-reach.md` |
| `[[m:words]]` 只能用在 `explainer/5`，而且裡面只能是一般文字 | 程式強制（拒絕建置） | `reference-impl/tools/carriers/common/content.py:154` |
| 說明頁沒有量到手機寬度就不蓋章 | 程式強制（FAIL） | `reference-impl/tools/carriers/html-explainer/gates.py:292` |
| PowerPoint 只在看不到視窗又沒有開簡報時才關 | 程式強制 | `reference-impl/tools/pptx-render/pptx_render.py:26` |

## 不宣稱

- 不宣稱關聯層在這個 repo 裡跑過真實資料：research graph（`rg.py`）沒有出貨，自測用替身回應驗證場館版型、作者群一行與關聯頁；
  沒有圖資料庫時整層只會印「庫內無資料」，這個狀態有控制項覆蓋，有資料的狀態只由替身覆蓋。
- 不宣稱示範成果展示所有功能：示範的 `story.json` 還是 `story@6`，所以 S21–S23（呈現形式）在 `story-gates.txt` 是 SKIP；關聯頁只有「沒有資料」的狀態；一篇一頁的簡報與它的側欄只有自測案例，沒有示範檔。
- 不宣稱說明頁新外觀在所有瀏覽器都一樣：截圖與量測都只用 Chromium；表格短欄的最小寬度沒有在 Firefox、Safari 或列印時看過。
- 不宣稱詞庫引用（`explainer/4` 的 `ref`）在這個 repo 能用：讀取器沒有出貨；這裡驗過的只有「沒有讀取器時一般詞彙照常、`ref` 報錯」。
- 不宣稱呈現形式登錄表的草稿形式（`empirical-data`、`ml-pipeline`）被驗證過：登錄表自己寫明第一次真跑才算校準；這個 repo 沒有用任何真實論文跑過任何一種形式（只有虛構示範論文，`story@6`）。
- 不宣稱逐步說明區塊在真實網站裡跑過：`HOSTS.md` 是原作者環境的接口規範，這個 repo 只跑 `build.py selftest` 的範例與壞輸入；播放器檔案的上游比對（AssetVault）同樣是 UNDETERMINED。
- L13 的五個範本封面自測控制在空白底上印 SKIP（沒有範本可比），所以「封面不留範本殘餘」在這個 repo 只有程式路徑被跑過，
  沒有被範本資料驗證過。
- v1.4.0 的乾淨環境：`verify/fresh_clone_run.txt` 的「v1.4.0 candidate」段，四次從乾淨 clone（commit 359c8a2）、空 HOME 的跑法：依賴齊全 13 of 13 ok、擋掉 PowerPoint 13 of 13 ok、
  拿掉 `node` 時 K3 明確失敗（12 of 13，`MISSING DEPENDENCY: Node.js on PATH`）、只用 Playwright 內附 Chromium（擋下安裝的 Google Chrome，模擬）13 of 13 ok。
  發版準備時較早的一輪，擋 PowerPoint 那次 K4 失敗過一次，之後單獨重跑三次都通過，原因沒有查清。
- v1.3.0 的乾淨環境：`verify/fresh_clone_run.txt` 的「v1.3.0 candidate」段，四次從乾淨 clone（commit d5f939a）、空 HOME 的跑法：依賴齊全 13 of 13 ok、擋掉 PowerPoint 13 of 13 ok、
  拿掉 `node` 時 K3 明確失敗（12 of 13，`MISSING DEPENDENCY: Node.js on PATH`）、模擬沒有 `cmd` 的主機 13 of 13 ok（K5b 50 passed、1 skipped）。
- v1.2.1 的乾淨環境：同一檔的「v1.2.1 candidate」段，四次從乾淨 clone（commit 084ee4c）、空 HOME 的跑法：依賴齊全 10 of 10 ok、擋掉 PowerPoint 10 of 10 ok、
  拿掉 `node` 時 K3 明確失敗（9 of 10，`MISSING DEPENDENCY: Node.js on PATH`）；模擬沒有 `cmd` 的主機時 K5b 為 50 passed、1 skipped，10 of 10 ok，
  同一模擬在 v1.2.0 是 K5b 1 failed（9 of 10）。這是在 Windows 上的模擬，不是 Linux 實跑；Linux 上的修正結果要等外部冷跑確認。
- v1.2.0 的乾淨環境：同一檔的「v1.2.0 candidate」段，五次從乾淨 clone（commit 65f7724）、空 HOME 的跑法：依賴齊全 10 of 10 ok、擋掉 PowerPoint 10 of 10 ok；
  把 `node` 從 PATH 拿掉時 K3 明確失敗（9 of 10，其餘九項 ok），失敗原因是 `build.py selftest` 自己印出的 `walkthrough: node is needed to check walkthrough data (the player model runs in node); install Node.js`（`common/walkthrough.py` 的原文）；
  擋掉 `jsonschema` 時 K1、K2、K3 失敗（7 of 10），擋掉 `playwright` 時 K2、K3、K4 失敗（7 of 10）。這三個必要依賴缺任何一個都是明確失敗，不是通過。擋依賴的工具是維護者本機的發版工具，不在這個 repo 裡。
- v1.1.0 的乾淨環境不是全綠：同一檔的「Earlier transcript (v1.1.0 candidate…)」段記了五次從乾淨 clone、空 HOME 的跑法。擋掉 PowerPoint 後 10 of 10 ok；
  有 PowerPoint 又把 USERPROFILE 指到空資料夾時，K2 第一次失敗（9 of 10，原因未查清），修正 COM 錯誤處理後的第五次是 10 of 10
  （PowerPoint 案例實際有跑），所以那次失敗沒有重現、也沒有被解釋；擋掉 jsonschema 或 playwright 時 K1／K3／K4 明確失敗。
- 不宣稱審計結論正確：腳本只證明「有寫、有出處、引句是原文」，不證明判斷是對的。
- 不宣稱在 Windows 以外能跑；macOS / Linux 未實測。
- 不宣稱在真實論文上的表現：這個 repo 只附虛構論文的成果；原作者在真實論文上的評估資料沒有出貨（有版權與個資問題）。
- L10 只量文字有沒有超出框、標題有沒有換行；投影片在 PowerPoint 裡好不好看，仍是人工驗收 A 必驗第 3 項。
- 說明頁與簡報的外觀沒有被任何檢查閘「證明好看」：版面量測只量溢出與填滿度，外觀由人看過才算數。
- carriers selftest 的上游素材比對（asset comparison）在沒有原作者 AssetVault 時是 UNDETERMINED，不是 PASS。
- 示範論文的文字層、頁圖由 `make_paper.py` 產生；K8 只比對文字層 sha256，不比對 PDF 位元組（PDF 內含時間戳記）。
