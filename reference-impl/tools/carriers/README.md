# carriers — 說明型交付物的載體位置（維護手冊）

說明型的網頁與簡報不手寫。內容照固定格式寫成一份內容檔 (content file)，由這裡登錄的載體 (carrier) 機械式產出成品，成品裡寫入產生印記 (generator stamp)。規則本體：`~/.claude\rules\explainer-deliverables.md`（使用者裁定 2026-10-09）。

## 一句話流程

```powershell
python -X utf8 ~/.claude\tools\carriers\build.py validate <名稱>.explainer.json
python -X utf8 ~/.claude\tools\carriers\build.py build --carrier html-explainer --content <名稱>.explainer.json --out <名稱>.html
python -X utf8 ~/.claude\tools\carriers\build.py build --carrier pptx-explainer --content <名稱>.explainer.json --out <名稱>.pptx
python -X utf8 ~/.claude\tools\carriers\build.py check <名稱>.html --content <名稱>.explainer.json
```

`build` 依序做：內容檢查 → 轉成載體 → 跑該載體的關卡 → 全過才蓋印記。這些都在一個暫存檔上做，全過才換上 `--out` 的正式檔名；任何一關失敗，原本的成品原封不動，也不會留下沒印記的檔。`check` 一定要帶 `--content`，不帶就看不出「內容已改、成品沒重建」。

說明網頁的外觀（2026-12-12 起，你裁的 R-look）：`build` 可加 `--look article`（文章版面）與 `--ground xuan|grid|none`（宣紙／稿紙／無底紋；只給 `--ground` 就是文章版面）。都不加時：同一個 `--out` 重建，若它帶著這個載體寫的、讀得到的印記，就沿用印記裡的外觀；新頁面，以及印記讀不到、不是這個載體寫的、或外觀值不認得的舊檔，用 `html-explainer/look.json` 的預設（2026-12-12 晚間起是文章版面＋宣紙，你裁的），`build` 那一行會說外觀從哪來。要改回原本的外觀，把 `look.json` 的 `"look"` 改成 `"plain"`。細節：`html-explainer/CARRIER.md`「Looks」。

相依套件：`jsonschema`、`python-pptx`、`Pillow`；網頁載體的寬度關卡另需 `playwright` 與 Chromium（`tools/page-fill-gate` 用）。

內容檔的寫法限制（`build.py validate` 會檢查）：
- 圖檔用相對路徑，而且要在內容檔所在資料夾之內（不能 `../` 到外面、不能用絕對路徑）；格式限 `.png`、`.jpg`、`.jpeg`、`.gif`（兩種載體都能嵌入的交集）。
- 詞彙的 `term`／`en`、出處的 `label`、`meta.author`、數字卡的 `value`／`unit` 是純文字欄位，不能放 `**` 或 `[[..]]`；其他文字欄位可以放，但 `[[..]]` 不能包在 `**粗體**` 裡。
- 內容雜湊 (content digest) 包含圖檔本身：只換圖、文字沒動，成品一樣會判成 `stale`。

## 這裡有什麼

| 位置 | 是什麼 |
|---|---|
| `schema/explainer-1.schema.json` | 內容格式 `explainer/1`：章節、段落、條列、步驟、表格、圖、提示框、數字卡、引言、詞彙、出處。只說「講什麼」，不含版面 |
| `schema/explainer-2.schema.json` | 內容格式 `explainer/2` = `explainer/1` 加一種區塊 `code`（照抄的指令或程式碼，等寬、逐字不改、不套行內標記；網頁版附複製鈕）。兩版都能建；新內容檔用 v2，舊的 v1 檔照舊 |
| `schema/explainer-3.schema.json` | 內容格式 `explainer/3` = `explainer/2` 加一種區塊 `walkthrough`（逐步說明：一張 SVG 圖＋每一步改圖上狀態的資料，可以分岔、移動、調程度）。資料格式是素材庫播放器的 `walkthrough/1`／`walkthrough/2`，由播放器自己的邏輯檢查。網頁版是可播放的元件加上每一步的定格（沒有腳本或列印時顯示）；簡報版每一步一頁 |
| `schema/explainer-4.schema.json` | 內容格式 `explainer/4` = `explainer/3` 加一個詞彙欄位 `ref`（引用鍵，例如 `site:course#broken-gap`）。帶 `ref` 的詞，建置時從該詞庫抄定義（滑過卡用一眼層、詞彙表用完整定義，有補充說明就能釘選展開），`gloss` 可省；自己寫的說法跟詞庫不同時給 WARN，不擋建置。查不到的鍵、或詞庫讀不到，建置失敗。舊檔不回補（你裁的 U4） |
| `schema/explainer-5.schema.json` | 內容格式 `explainer/5` = `explainer/4` 加一種行內標記 `[[m:文字]]`（重點句）。網頁版是螢光筆，捲到時劃過；簡報版是粗體。給一節裡最該帶走的那一句用，一般強調照舊用 `**粗體**`。裡面只能放純文字，括號要成對，不能跨行。寫在節的摘要裡會跟著摘要出現在每一處，所以寫在內文最好；只有一節的頁面，本節重點只在側欄，看不到螢光筆。舊檔要用時把 `schema` 改成 `explainer/5`，不改就照舊（舊檔的文字裡若本來就有 `[[m:` 這四個字元，現在會被擋下；2026-12-22 查過這台機器的 18 份，沒有）。標準範例現在是 v5 |
| `common/termref.py` | 解析 `ref`：透過 `tools/lexical-authorities/lexq.py` 讀詞庫；也替沒帶 `ref` 的詞查各詞庫，同詞不同定義時給 WARN |
| `common/walkthrough.py`、`common/vendor/step-player/` | 逐步說明的共用處理：用 node 跑播放器邏輯做檢查，用無頭瀏覽器跑真正的播放器拍下每一步的定格。播放器檔案由素材庫 `consumers.py` 取用（`common/asset-choices.json`，同步模式），不是手抄 |
| `common/` | 所有載體共用、且只有這些共用：內容檢查 (`content.py`)、行內標記解析 (`inline.py`：`**粗體**`、`[[g:詞彙]]`、`[[r:出處]]`、`[[s:章節]]`、`[[m:重點句]]`)、印記 (`stamp.py`) |
| `registry.json` | 載體登錄表：編號、版本、狀態、吃哪種內容格式、產出副檔名、適合的讀法、關卡、上游來源、何時要複查 |
| `HOSTS.md` | 網站端接口與通用狀態規範 (host-embed contract, HE-1..HE-10)：既有網站怎麼放元件（標記寫法、建置時展開、執行檔來源）、網站交給元件的全站狀態（動態、語言）、每個網站宣告並可偵測的安裝狀態 `embed-host.json`。目前只有定義，還沒裝進任何網站 |
| `html-explainer/` | 說明網頁：單一 HTML 檔，沿用已驗收的研究站閱讀框架（左側導覽、右側本節速查、可拖寬可收合、滑過看定義） |
| `pptx-explainer/` | 說明簡報：16:9 PPTX，沿用 AssetVault 的 python-pptx 輔助程式（中文字型、語言標記、字級分層、防孤行） |
| `samples/sample.explainer.json` | 標準範例內容；任何載體改動都要用它重建並通過 |
| `samples/built/` | 範例的成品，給人打開看用（不進 git，隨時可用 `build` 重建） |
| `build.py` | 唯一入口：`list`、`validate`、`build`、`check`、`scan`、`selftest` |

## 隔離規則（為什麼一個載體一個資料夾）

- 每個載體只引用 `common/`，**不引用別的載體**。改網頁載體不會動到任何簡報，反之亦然。
- 每個載體資料夾都有：`CARRIER.md`（自己的規則、內容與版面對照表、改版紀錄）、`render.py`、`gates.py`、`vendor/`（上游檔案的逐位元組複本，記 sha256 與出處）、`tests/`。
- 上游（AssetVault 的閱讀框架或簡報輔助程式）有新版時，登錄表的 `review_when` 會觸發：更新 `vendor/` 複本、升版本號。複本是複本，上游路徑只是出處，不是依賴。

## 維護規則

1. **改一個載體**：只改它的資料夾 → `registry.json` 該列 `version` +1 → `CARRIER.md` 改版紀錄加一行 → 跑 `build.py selftest`，要 ALL PASS。selftest 預設包含每個載體的單元測試（約 1 分鐘）；`--quick` 跳過單元測試，只能在修改途中用，不能當改版關卡。登錄表的 `gates` 欄要和載體實際跑的關卡一致，selftest 會比對。舊成品保留它當時的版本印記，要更新就重建。
2. **加一個載體**（例如新的簡報樣式、文件格式）：開新資料夾（同樣四件＋tests）→ 登錄表加一列 → `selftest` 用標準範例跑過。資料夾有 `render.py` 卻沒登錄、或登錄了卻沒資料夾，`selftest` 都會判失敗。
3. **退役一個載體**：登錄表 `status` 改成 `retired`，資料夾不刪。
4. **內容格式不夠用**：改格式（新版本號），所有吃這個格式的載體一起更新並通過 `selftest`；不在某一份交付物裡另開旁路。
5. **成品不手改**：要改字改內容檔，要改版面改載體，然後重建。`check` 會把手改過的成品判成 `edited`，內容改了但沒重建的判成 `stale`。

## 判決的嚴重度與看得到／看不到什麼

- `build`：內容或關卡失敗＝**FAIL**，不蓋印記（下游要拿去用的東西，硬性）。
- `check`：`ok`／`unstamped`／`edited`／`stale`，非 ok 一律 exit 1。
- `scan <資料夾>`：只列出每個 HTML／PPTX 的判決，不擋任何東西。
- 看得到：成品是不是由登錄的載體、從哪份內容（含圖檔）、哪一版產生；建好之後有沒有被改過，包括檔案屬性（例如 PPTX 標題）和印記本身；內容是否已經比成品新（要帶 `--content`；`scan` 不比對內容，所以看不到這一項）。
- **看不到**：內容寫得好不好、畫面好不好看。網頁的寬度與結構、簡報的字級與框位置有各自的關卡，但最後的畫面要由人看過才算。

## 設計時查過的既有做法（prior-art）

`references/PROJECTS.md` 與 recall 查詢；AssetVault `candidates/research-site-shell`（當時的閱讀框架；2026-10-18 起升格為資產 `assets/pattern-template/html-css/research-site-shell`，D-40）與 `assets/pattern-template/python/pptx-deck-builder`；`rules/deliverable-doc-refs.md`、`rules/office-deck-deliverables.md`、`rules/node-promotion.md` PR-3；記憶 `generic-verification-layer-trigger`（2026-09-29 判斷跨載體層太早，這次由使用者裁定推翻）；open-slide-borrow-deck 的 `check_deck.py`；paper-story 的 `render_story.py`／`lab_deck.py` 與 claude-se-history 的 `build_site.py`（專案內既有的產生器，列為舊制，不回頭改）。
