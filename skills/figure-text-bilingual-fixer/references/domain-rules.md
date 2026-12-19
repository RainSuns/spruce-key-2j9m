# G04 科研图文字修正与中英双语排版 — 领域规则、字段字典与提示词模板（v7.1）

## 1. 场景分流与防失分核心规则

1. **生图模型优先 + 零漂移保护**：
   - **局部定点修正（1–6 处：错字、三处文字/公式、长标题重排、阈值删除）**：将干净原图 `/input/original.png` 传入平台生图模型得到 `/app/work/model_edited.png`，再执行 `composite --auto-boxes --feather 3 --tone-match`（内置 ±4px 全局平移配准、中值 2px 边缘色温对齐与 4px 边墨裁切告警），数学保证框外 `outside_changed_pixels == 0`。
   - **整图流程图词表转译（`terms.json` ≥ 8 词条）**：Pass 1 全画布转译至 `/app/work/pass1.png` → 审阅 3× 放大 `audit_sheet.png` → 若仅 1–3 个节点有瑕，仅针对这 1–3 处生图得 `pass2.png`，再以 `composite --source /app/work/pass1.png --edited /app/work/pass2.png --output /app/output/figure.png --auto-boxes --feather 3 --tone-match` 锁死 Pass 1 的全部完美节点！
   - **严禁用 Pillow `typeset.py` 替代生图模型处理复杂科研插图、化学/数学公式或带边框流程图**；仅当运行环境无可用生图模型时才使用 `typeset.py` 兜底。
2. **词表方向、多行换行与覆盖**：
   - `terms.json`（或回退 `terms.csv`）含显式 `source/target` 时严格按给定方向；仅含 `en/zh` 双列时按目标语言自动对齐；长中文/英文标签为防截断而自然换行时，词表核验对换行空白容错但严禁漏译或错字；
   - 原图中确实不存在的词表条目须登记在 `not_in_figure_terms` 中说明原因，不得静默忽略或虚构修改。
3. **双语与删除特例**：
   - `requested_language_mode == "bilingual"` 时，普通译文设两行 `display_text`（如 `"特征提取\nFeature Extraction"`）；双语同时纠错时设 `approved_secondary`；中英共用符号/缩写（如 `MMPs`、`pH`、`DNA`）写明 `shared_label_reason` 即可单行保留；
   - 删除标签设 `action: "delete"`（兼容 `remove`/`erase`）、`expected_text: ""`、`display_text: ""`。
4. **紧急兜底 `typeset.py` 特性（仅无生图模型时使用）**：
   - 支持跨 OS 字体家族等价匹配（`Arial`↔`Liberation Sans`/`DejaVu Sans`、`SimHei`/`Microsoft YaHei`↔`Noto Sans CJK SC`）、逐字 CJK+希腊/上下标混合字库回退、`color: "auto"` 暗底自适应白字、`background: "auto"` 中位底色采样、`preserve_borders: true`、`rotate_degrees`（`90`/`-90`/`270`）与科学单位原子不拆行。

## 2. 生图/编辑模型精确提示词模板

调用 `environment/resources.yaml` 声明的平台生图/编辑模型时，**务必直接输入干净的 `/input/original.png`（严禁输入带网格线的 `grid_overlay.png`）**：

```text
Edit ONLY the specified text labels in this scientific figure. Keep ALL non-target graphics,
curves, data points, icons, arrows, leader lines, borders, layout, aspect ratio, colors, and
unlisted text 100% identical to the original image.

Target language mode: <zh | en | bilingual>
Typography constraints: <font_family / crisp anti-aliased rendering / balanced size / high contrast / wrap long labels cleanly onto 2 lines without overlapping borders or arrows>

Exact label changes (follow spelling, case, units, subscripts/superscripts, Greek letters verbatim):
1. [Region / Position]: "<original_text>" -> "<exact target text or 2-line bilingual text>"
2. [Region / Position]: "<original_text>" -> REMOVE cleanly and restore local background seamlessly (no ghost ink or box outline)

Hard rules:
- Do NOT abbreviate, paraphrase, or drop qualifiers/units (preserve mW vs MW, mg vs Mg, minus sign, CO₂, 10⁻³, p < 0.001, 95% CI).
- Do NOT translate terms not listed above or alter arrows, curves, legends, or axis ticks.
- Output at the exact same aspect ratio and crisp high resolution as the input.
```

## 3. `labels-spec.json` 核心字段速查

| 字段 | 适用模式 | 说明 |
|---|---|---|
| `edit_mode` | 通用 | `model_composite`（局部零漂移回贴，`<8` 词条默认）/ `model_full_canvas`（整图流程图，`>=8` 词条默认）/ `typeset`（无生图模型兜底） |
| `requested_language_mode` | 通用 | `zh` / `en` / `bilingual`（`init` 自动从 `capability_scope.json` / `task.md` 预填） |
| `protected_boxes` | 通用 | 禁改邻近图形/箭头/引导线像素框列表 `[[x1,y1,x2,y2], ...]` |
| `not_in_figure_terms` | 通用 | `terms.json` 中确认未出现在原图的词条排除清单 |
| `labels[].action` | 通用 | `replace`（默认）或 `delete`（删除冗余阈值/标注时设 `expected_text: ""`） |
| `labels[].verified_in_figure` | 通用 | 目视核对 3× 放大对比条后用 `mark-verified --all --preserve-graphics --font-ok` 批量置 `true` |
| `contract_fields` / `result_overrides` | 通用 | 注入或覆写 `output_contract` 自定义顶层字段（保持 `case_id` 锁定） |
