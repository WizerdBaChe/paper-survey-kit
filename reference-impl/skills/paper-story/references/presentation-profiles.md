---
xi: 1
what: paper-story 呈現形式登錄表——每篇論文宣告一種形式，決定圖序、表格標籤、數字條件、證據標籤與比較欄位 (paper-story presentation-profile registry: slots, labels, number conditions, evidence tags, comparison columns per paper)
tags: [reference, paper-story, presentation-profile]
aliases: [呈現形式登錄表, presentation profiles]
date: 2026-12-07
status: live
source: outputs/papersurvey-presentation-profiles-20261207/設計_呈現形式軸與survey層頁面_20261207.md §3.1 (ruled 2026-12-07: OQ-1..OQ-4)
---

# Presentation profiles (story@7 `presentation.profile`)

The presentation rules of paper-story grew out of device papers (structure → mechanism → result, ER/IL columns). A paper of
another kind (a review, a social-science data study, a data-science pipeline) forced into them fills cells that do not exist.
A **profile** is declared **per paper** after the N2 axis is written and before tiles are chosen (the axis tells whether the
paper builds a thing, measures a thing or explains data). It changes only N4 presentation, never N2/N3: switching a run's
profile needs no re-read. A survey may mix profiles (OQ-2); survey pages use only the columns the papers share.

**How to choose (one line):** a made / measured device or process → `device`; a paper whose subject is other papers →
`review`; anything else, or unsure → `generic`. The two drafts are chosen only by name, and their first real run is their
calibration (review-when below).

## Rules (design §3.1, invariants INV-P1..P4)

- **INV-P1 a missing slot is declared, never filled.** A slot this paper does not have goes into
  `presentation.slots_missing[] = {slot, why}`; no other figure stands in for it. Gate S23 asks each slot for a tile OR a
  declared absence with a why — never "every slot needs a figure".
- **INV-P2 slot order is a suggestion.** It orders the tiles and sets the allowed `step` values; an author who reorders says
  why in the tile's `why`.
- **INV-P3 undeclared:** story@7 → `generic`; story@6 → `device` (every @6 run was a device paper; on 2026-12-07 the library
  held no @6 run at all); @5 and older → undeclared (no profile gate runs; lab_deck falls back to its title guess for review).
- **INV-P4 per paper.** A survey mixes profiles freely.

## Registry

The JSON block below is the one machine home of the profiles: `render_story.py`, `lab_deck.py` and `story_explainer.py`
read it through `render_story.load_profiles()`; the schema's `step` enum is the union of every profile's steps (selftest
`profiles-in-sync`). Edit here, never in the scripts.

- `slots`: ordered; each slot names the tile `step` values that fill it. `side-evidence` is never a slot (S4 caps it at one).
- `labels`: display label per fixed table key (`structure / features / method / result / conclusion`); the keys never change,
  so @6 tables stay valid. `device` labels are the lab's own (B1, ruling 2026-09-03) and are not to be rewritten.
- `number_conditions`: what every `onepage.numbers[]` entry must carry in `conditions{}` beside `value`, `unit`, `kind`, `locator`.
- `evidence_tags`: E-kind (paper-distill `claim-audit.md`: E1 raw data, E2 aggregate, E3 inference / simulation / model, E4
  external) → the tag printed before the number in the Result cell (`zh` on class A pages, `en` on lab slides).
- `comparison_columns`: default survey comparison columns; a survey's default is the intersection over its papers' profiles.
- `script_order`: order of the one-page speaker notes (`tiles` = each tile's notes in slot order).

```json
{
 "device": {
  "status": "live",
  "for": "device / process experiments (most lab papers)",
  "slots": [
   {"slot": "structure", "steps": ["context"]},
   {"slot": "mechanism", "steps": ["mechanism"]},
   {"slot": "result", "steps": ["series", "trend"]}
  ],
  "steps": ["context", "series", "trend", "mechanism", "side-evidence"],
  "labels": {"structure": {"en": "Structure", "zh": "結構"}, "features": {"en": "Features", "zh": "特色"},
             "method": {"en": "Method", "zh": "方法"}, "result": {"en": "Result", "zh": "結果"},
             "conclusion": {"en": "Conclusion", "zh": "結論"}},
  "number_conditions": ["operating_point", "size"],
  "evidence_tags": {"E1": {"zh": "[實驗]", "en": "[exp]"}, "E2": {"zh": "[彙整]", "en": "[compiled]"},
                    "E3": {"zh": "[模擬]", "en": "[sim]"}, "E4": {"zh": "[外部驗證]", "en": "[external]"}},
  "comparison_columns": [
   {"key": "source", "label": {"en": "Paper", "zh": "論文"}},
   {"key": "structure_type", "label": {"en": "Structure", "zh": "結構類型"}},
   {"key": "operating_point", "label": {"en": "Operating point", "zh": "操作點"}},
   {"key": "size", "label": {"en": "Size", "zh": "尺寸"}},
   {"key": "metric", "label": {"en": "Key metric", "zh": "主要指標"}},
   {"key": "speed", "label": {"en": "Speed", "zh": "速度"}},
   {"key": "evidence", "label": {"en": "Sim / exp", "zh": "模擬／實驗"}}
  ],
  "script_order": ["source_line", "purpose_line", "tiles", "relevance_line"]
 },
 "review": {
  "status": "live",
  "for": "reviews (the R7 profile, formal-deck.md §2c)",
  "slots": [
   {"slot": "background", "steps": ["background"]},
   {"slot": "taxonomy", "steps": ["taxonomy"]},
   {"slot": "families", "steps": ["family"]},
   {"slot": "comparison", "steps": ["comparison"]}
  ],
  "steps": ["background", "taxonomy", "family", "comparison", "side-evidence"],
  "labels": {"structure": {"en": "Structure", "zh": "結構"}, "features": {"en": "Features", "zh": "特色"},
             "method": {"en": "Method", "zh": "方法"}, "result": {"en": "Result", "zh": "結果"},
             "conclusion": {"en": "Conclusion", "zh": "結論"}},
  "number_conditions": ["family", "range"],
  "evidence_tags": {"E1": {"zh": "[原始資料]", "en": "[data]"}, "E2": {"zh": "[彙整]", "en": "[compiled]"},
                    "E3": {"zh": "[推論]", "en": "[inferred]"}, "E4": {"zh": "[外部驗證]", "en": "[external]"}},
  "comparison_columns": [
   {"key": "source", "label": {"en": "Paper", "zh": "論文"}},
   {"key": "family", "label": {"en": "Family", "zh": "家族"}},
   {"key": "scale", "label": {"en": "Yardstick", "zh": "比較尺"}},
   {"key": "range", "label": {"en": "Range", "zh": "範圍"}}
  ],
  "script_order": ["source_line", "purpose_line", "tiles", "relevance_line"]
 },
 "generic": {
  "status": "live",
  "for": "fallback: none of the above, or unsure",
  "slots": [],
  "steps": ["argument", "side-evidence"],
  "labels": {"structure": {"en": "Structure", "zh": "結構"}, "features": {"en": "Features", "zh": "特色"},
             "method": {"en": "Method", "zh": "方法"}, "result": {"en": "Result", "zh": "結果"},
             "conclusion": {"en": "Conclusion", "zh": "結論"}},
  "number_conditions": [],
  "evidence_tags": {"E1": {"zh": "[E1]", "en": "[E1]"}, "E2": {"zh": "[E2]", "en": "[E2]"},
                    "E3": {"zh": "[E3]", "en": "[E3]"}, "E4": {"zh": "[E4]", "en": "[E4]"}},
  "comparison_columns": [
   {"key": "source", "label": {"en": "Paper", "zh": "論文"}},
   {"key": "question", "label": {"en": "Question", "zh": "研究問題"}},
   {"key": "finding", "label": {"en": "Main finding", "zh": "主要發現"}}
  ],
  "script_order": ["source_line", "purpose_line", "tiles", "relevance_line"]
 },
 "empirical-data": {
  "status": "draft",
  "review_when": "the first real empirical-data run (humanities / social-science quantitative or qualitative data study): recalibrate slots, conditions and columns on it before promoting",
  "for": "humanities / social-science data studies (user-named 2026-12-07)",
  "slots": [
   {"slot": "question", "steps": ["question"]},
   {"slot": "data", "steps": ["data"]},
   {"slot": "method", "steps": ["model"]},
   {"slot": "finding", "steps": ["finding"]},
   {"slot": "interpretation", "steps": ["interpretation"]}
  ],
  "steps": ["question", "data", "model", "finding", "interpretation", "side-evidence"],
  "labels": {"structure": {"en": "Question", "zh": "研究問題"}, "features": {"en": "Data", "zh": "資料"},
             "method": {"en": "Method", "zh": "方法"}, "result": {"en": "Finding", "zh": "發現"},
             "conclusion": {"en": "Conclusion", "zh": "結論"}},
  "number_conditions": ["sample_n", "time_place", "instrument", "uncertainty"],
  "evidence_tags": {"E1": {"zh": "[觀察資料]", "en": "[observed]"}, "E2": {"zh": "[彙整]", "en": "[compiled]"},
                    "E3": {"zh": "[模型推估]", "en": "[model]"}, "E4": {"zh": "[外部驗證]", "en": "[external]"}},
  "comparison_columns": [
   {"key": "source", "label": {"en": "Paper", "zh": "論文"}},
   {"key": "question", "label": {"en": "Question", "zh": "研究問題"}},
   {"key": "data_n", "label": {"en": "Data and n", "zh": "資料來源與 n"}},
   {"key": "method", "label": {"en": "Method", "zh": "方法"}},
   {"key": "finding", "label": {"en": "Main finding", "zh": "主要發現"}},
   {"key": "effect", "label": {"en": "Effect size", "zh": "效果量"}}
  ],
  "script_order": ["source_line", "purpose_line", "tiles", "relevance_line"]
 },
 "ml-pipeline": {
  "status": "draft",
  "review_when": "the first real ml-pipeline run (data science, layered model, pipeline paper): recalibrate slots, conditions and columns on it before promoting",
  "for": "data-science / layered-model / pipeline papers (user-named 2026-12-07)",
  "slots": [
   {"slot": "task_data", "steps": ["task"]},
   {"slot": "architecture", "steps": ["architecture"]},
   {"slot": "evaluation", "steps": ["evaluation"]},
   {"slot": "ablation", "steps": ["ablation"]}
  ],
  "steps": ["task", "architecture", "evaluation", "ablation", "side-evidence"],
  "labels": {"structure": {"en": "Task", "zh": "任務"}, "features": {"en": "Data", "zh": "資料"},
             "method": {"en": "Architecture", "zh": "架構"}, "result": {"en": "Evaluation", "zh": "評估"},
             "conclusion": {"en": "Conclusion", "zh": "結論"}},
  "number_conditions": ["dataset_split", "metric", "baseline", "compute"],
  "evidence_tags": {"E1": {"zh": "[測試集結果]", "en": "[test set]"}, "E2": {"zh": "[彙整]", "en": "[compiled]"},
                    "E3": {"zh": "[作者推論]", "en": "[author inference]"}, "E4": {"zh": "[外部重現]", "en": "[reproduced]"}},
  "comparison_columns": [
   {"key": "source", "label": {"en": "Paper", "zh": "論文"}},
   {"key": "task", "label": {"en": "Task", "zh": "任務"}},
   {"key": "dataset", "label": {"en": "Dataset", "zh": "資料集"}},
   {"key": "metric", "label": {"en": "Metric", "zh": "指標"}},
   {"key": "baseline", "label": {"en": "Baseline", "zh": "基準線"}},
   {"key": "score", "label": {"en": "Score", "zh": "成績"}}
  ],
  "script_order": ["source_line", "purpose_line", "tiles", "relevance_line"]
 }
}
```

## Per profile

- **device** — the lab's own page (structure → mechanism → result, side-evidence optional). Mechanism is the slot most often
  missing (a paper that only reports a trend): declare it. Labels stay the lab's five (B1).
- **review** — formalises the R7 profile (formal-deck.md §2c): background → taxonomy (the classification axis) → families →
  comparison table. Its Result row is the headline comparison with ranges (R7-8). lab_deck reads this field to skip the
  Fabrication page in L9 (the title guess stays only for undeclared runs).
- **generic** — no default slot order; tiles carry `argument` (or `side-evidence`). The lab's five labels stay, but a cell
  that does not apply may read 「本文不適用：<why>」. Numbers need only `kind`; tags print the E-kind itself.
- **empirical-data** (draft) — question → data / sample → method / model → finding → interpretation. Interpretation is the
  "why" slot (the device mechanism's counterpart).
- **ml-pipeline** (draft) — task / data → architecture → evaluation against a baseline → ablation. Ablation is the "why"
  slot.

## Out of scope

Auto-classifying a paper's profile; removing sub-panel labels from crops (G6 stays a manual delivery checklist item:
re-letter panels and write inset numbers outside the figure, tile `relabeled: true`); class B single-paper device page order
(still waits for the first ruled device deck, formal-deck.md §2c).
