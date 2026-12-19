---
name: figure-text-bilingual-fixer
description: Correct scientific labels, numbers, symbols, formulas, and Chinese/English/bilingual typography on raster figures (G04). Prioritizes platform image-model editing on clean original.png with auto-registered translation/median-tone zero-drift back-compositing (guard-composite) for localized edits and Pass-2 isolated node-locking for full-flowchart translations, plus 3x zoomed audit sheets, batch mark-verified, language-lock output hygiene, and contract-safe label verification delivery.
license: MIT
metadata:
  version: "7.1.0"
  compatibility: "Python 3.9+ with Pillow (optional fontTools / tesseract)"
---

# 科研绘图｜G04 文字修正与中英双语排版（v7.1）

> 预算护栏：**64 请求 / 900 秒 / 16,384 tokens**。按 **盘点 (`init`) → 生图模型主轨改图与零漂移保护 (`composite` / Pass-2 锁框) → 3× 放大目检、批注核验与洁净交付 (`mark-verified` + `build` + `verify`)** 三步闭环执行；提示词模板与字段字典见 [references/domain-rules.md](references/domain-rules.md)。

## 4 条不可违背的红线
1. **逐字逐符号零差错**：严格按 `/input/task.md`、`capability_scope.json`、`terms.json`/`terms.csv` 与 `font_rules.json` 执行；保留大小写（`mW`≠`MW`、`mg`≠`Mg`）、正负号、上下标（`CO₂`、`10⁻³`、`L⁻¹`）、希腊字母、统计标注（`p < 0.001`、`95% CI`）与科学限定语，绝不缩略、删词或自译未授权术语。
2. **语言版本硬锁定**：`requested_language_mode` 仅取 `zh` / `en` / `bilingual`；绝不因中文提问擅改要求保持英文的图稿，也不在 `/app/output/` 遗留草稿图或多余错误语言副本。
3. **非目标图形与引导线 100% 原样保留**：原有曲线、数据点、图标、箭头、引导线、边框、配色与未列出文字必须原样保留。
4. **生图模型优先（严禁用 Pillow 硬糊复杂科研图）**：只要 `environment/resources.yaml` 提供可用生图/编辑模型，所有场景（定点改字、公式修正、长标题重排、阈值删除、整图词表翻译）**一律优先调用平台生图模型**；`typeset.py` 仅作无可用生图模型时的紧急兜底，严禁在复杂插图/公式/带边框卡片上替代生图模型。

---

## 第 1 步：盘点输入与生成规格骨架（`init`）

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" init \
  --case /input/case.json --input /input --work /app/work --output /app/output
cp /app/work/labels-spec.starter.json /app/work/labels-spec.json
```

> 仅首次复制 starter 模板（已自动推断 `requested_language_mode` 与推荐 `edit_mode`），后续直接修改 `/app/work/labels-spec.json`。

阅读 `/app/work/corpus-digest.md`（汇集完整 `resources.yaml` 环境变量名、契约目标名、`capability_scope.json`、`font_rules.json`、完整 `terms.json`/`terms.csv` 与 `task.md`）。**注意：`/app/work/grid_overlay.png` 仅用于目视读取像素框，严禁将 `grid_overlay.png` 传给生图模型！生图模型必须直接输入干净原图 `/input/original.png`！**

---

## 第 2 步：生图模型主轨改图与零漂移保护（按规模二选一）

### 路径 A — 局部定点修正（1–6 处：错字、三处公式、长标题换行、删除冗余阈值）
1. 将**干净原图 `/input/original.png`** 与逐条精确修改清单、目标语言及禁改声明（模板见 [references/domain-rules.md](references/domain-rules.md)）交平台生图模型，保存至 `/app/work/model_edited.png`。
2. 运行**自动平移配准 + 中值环色温对齐 + 零漂移羽化回贴**（自动发现真实变化区，数学保证框外 `outside_changed_pixels == 0` 且不因手猜窄框裁掉长标题或新公式）：
```bash
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" composite \
  --source /input/original.png --edited /app/work/model_edited.png \
  --spec /app/work/labels-spec.json --output /app/output/figure.png \
  --work /app/work --auto-boxes --feather 3 --tone-match
```
- **防裁切铁律**：优先使用 `--auto-boxes`（默认 `diff_threshold=22` 可同时捕获浅灰阈值删除与扩展长标题）；若手填 `box` 且日志告警 `clipped_box_warnings`，立即放宽 `box` 或加 `--auto-expand` 重跑。若扩展长标题导致整条横幅平移且模型全图洁净无漂移，可直接存至 `/app/output/figure.png` 并设 `"edit_mode": "model_full_canvas"`。

### 路径 B — 整图流程图按词表全量转译（`terms.json` 多节点框，如 ≥ 8 词条）
1. **Pass 1 全画布模型转译**：将干净 `/input/original.png` 与完整编号的 `terms.json` 对照表传入生图模型，要求长中文标签自动两行换行不截断不碰边框，保存至 `/app/work/pass1.png` 并先复制为 `/app/output/figure.png`（`labels-spec.json` 保持 `"edit_mode": "model_full_canvas"`）。
2. **先审 3× 放大图再决定是否 Pass 2 锁框修补**：运行一次 `build` 生成 `/app/work/audit_sheet.png`（自动对多框变化区切出 3× 放大对比条）并原尺寸核对 `/app/work/pass1.png`：
   - 若全部节点准确清晰，直接进入第 3 步；
   - 若仅有 **1–3 个节点**漏译/错字/截断：**切忌重跑整图覆盖已完美的 25+ 个好框！** 让生图模型针对 `/app/work/pass1.png` 仅修正这 1–3 处得到 `/app/work/pass2.png`，再用 `composite --source /app/work/pass1.png --edited /app/work/pass2.png --output /app/output/figure.png --work /app/work --auto-boxes --feather 3 --tone-match` 把 Pass 1 的全部好框 100% 锁死，仅换入修好的 1–3 个节点！

*(紧急兜底：仅当环境无可用生图模型时，方可调用 `typeset.py` 精排纯色底图，详见 [references/domain-rules.md](references/domain-rules.md)。)*

---

## 第 3 步：3× 放大目视核对、批注核验与洁净交付（`mark-verified` + `build` + `verify`）

打开 `/app/work/audit_sheet.png` 与最终 `/app/output/figure.png` 逐条原尺寸复核（拼写、大小写、小数点、正负号、上下标、单位、语言锁、删除项无残影、非目标图形无漂移；原图未出现的词表条目列入 `not_in_figure_terms`）。**全部目视确认无误后**，用一键命令回写核验标志（免除 30+ 词条手改 JSON 报错）并构建终检：

```bash
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" mark-verified \
  --spec /app/work/labels-spec.json --all --preserve-graphics --font-ok
python3 -B "$SKILL_DIR/scripts/label_fix_guard.py" build \
  --spec /app/work/labels-spec.json --case /input/case.json \
  --input /input --work /app/work --output /app/output
python3 -B /app/output/verify_labels_fix.py /app/output
```

### 交付终检清单
- [ ] **契约与洁净目录**：`/app/output/` 仅含目标成图（默认 `figure.png`）、`labels_check.json`、`label_verification.json`、`label_verification.md` 与 `result.json`（`status == "completed"`），无草稿图或错误语言副本。
- [ ] **四维零缺陷**：① 文字/数字/符号/单位 100% 准确；② 语言版本严格匹配；③ 排版清晰无重叠无截断；④ 非目标图形与引导线零漂移，`verify_labels_fix.py` 返回 `VERIFY PASS`。
