---
name: slide-template-adapter
description: Native academic PPTX template migration and template-based deck builder with cover/picture-aware layout selection, hybrid placeholder inheritance (zero ghost placeholders), zero-autofit OOXML stripping, non-invasive 2D edge-band probing, card/group/table/theme-aware WCAG contrast adaptation, 4:3/16:9 narrow-canvas scaling, internal slide hyperlink rebinding, single-pass auto-reverting font micro-refit, automatic PDF figure cropping (figure_id), numeric provenance map (content_map.json), independent OOXML integrity audit (template_integrity.json), and versioned rollback chain.
license: MIT
metadata:
  version: "8.0.0"
  compatibility: "Python 3.9+ with python-pptx, Pillow (optional PyMuPDF / LibreOffice)"
---

# 学术演示稿模板适配引擎（Slide Template Adapter v8.0.0）

> 预算护栏：**64 请求 / 900 秒 / 16,384 tokens**。两命令闭环：**盘点与自动切图 (`init`) → 选定模式编排 (`deck-spec.json`) → 原生构建、实测微调、OOXML 独立审计与版本落盘 (`build`)**；样例见 [assets/deck-spec-template.json](./assets/deck-spec-template.json)，字段字典见 [references/domain-rules.md](./references/domain-rules.md)。

## 核心原则
1. **真实母版/占位符继承 + 零模板改写 + 零静默缩字**：直接基于目标 `template.pptx` 真实母版与版式成稿（核验 `template_xml_changed == []` 与 `template_integrity.json` 字节级一致）；封面自动匹配 `Title Slide`，内容页优先混合占位符继承并清理多余空占位符（杜绝幽灵框）；保存前自动剥离 `<a:normAutofit>`/`<a:spAutoFit>`，杜绝静默缩字变形。
2. **智能对比度、2D 页眉避让与单次防回退微调**：深浅翻色覆盖文本框、卡片/组合、背景图 `blipFill`、母版 `txStyles` 与透明单元格表格（仅对 WCAG < 3.0 翻色）；有 LibreOffice+PyMuPDF 时实测母版页眉页脚并做最多 1 轮有界字号微调（保底：标题 `>= 16 pt`、正文 `>= 11 pt`、表头 `>= 9.5 pt`、表体 `>= 9.0 pt`，未严格降溢出自动回退）。
3. **自动论文切图 + 科学数值溯源 + 严谨内容护栏**：`init` 自动以 220 DPI 去图注裁剪 PDF 插图（`/app/work/auto_figures/fig_XX.png`，模式 B 直接填 `"figure_id": "fig_01"`）；每次构建自动产出 `content_map.json`（逐页核验正文/表格/讲稿的科学数值来源）、`template_integrity.json`、`independent_audit.json` 与 `versions/v*.pptx` + `change_log.md` + `reproduce.sh`。**严禁在封面打印内部 `case_id` 或 `/input/` 路径；表格/要点与源数据行 1-to-1 绑定；杜绝标题、要点与讲稿三处原句照抄。**
4. **100% 原生保真**：完整保留精确页数、原生图表与内嵌 `.xlsx`（负值柱安全）、合并表、裁切图、`.svg` 光栅化、旋转 PDF 裁图、组合图形、跨页内部链接与讲稿；自动检查嵌入图片纵横比畸变（`<= 8%`）。

## 第 1 步：盘点目标模板、原稿与自动切图（`init`）

```bash
S=/skills/weekly-skill/scripts/ppt_engine.py
python3 -B "$S" init --case /input/case.json --input /input --work /app/work --output /app/output
cp /app/work/deck-spec.starter.json /app/work/deck-spec.json
```

阅读 `/app/work/corpus-digest.md` 与 `/app/work/pptx-inventory.json`，核对目标模板 `masters[].layouts[].placeholders`、源稿 `shape_id` 与自动切图清单 `auto_figures`。

## 第 2 步：编排 `deck-spec.json`（双模式任选其一）

### 模式 A：原稿迁入目标模板（同时提供 `starting_deck_rel` + `template_rel`）
- **A1 零配置全册自动迁移（首选）**：设 `"mode": "from_template"` 与 `"slides": []`，自动按原页序迁移并保留页数、讲稿、图表/工作簿、合并表与裁切图：
```json
{"case_id": "ADAPT_01", "mode": "from_template", "template_rel": "target_template.pptx", "starting_deck_rel": "starting.pptx", "output_pptx_name": "presentation.pptx", "slides": []}
```
- **A2 显式版式/槽位与论文证据映射**：同时提供源论文/CSV 或需定点指定版式时，列出 `source_slide`、`master_index`/`layout_index`/`layout_name`、可选 `lock_size_ids`、`slots` 与 `source_anchors[]`。

### 模式 B：无原稿，基于论文/数据套模板新建（仅 `template_rel`，省略 `starting_deck_rel`）
```json
{
  "case_id": "BUILD_01", "mode": "from_template", "template_rel": "target_template.pptx",
  "output_pptx_name": "presentation.pptx", "audience": "同行评审", "time_budget_minutes": 8,
  "slides": [
    {"slide_number": 1, "layout_index": 0, "narrative_role": "title", "title": "论文真实主标题（禁填case_id）", "bullets": ["副标题与作者单位"], "seconds": 45, "speaker_notes": "开场导引与研究动机。", "source_anchors": [{"source_rel": "paper.pdf", "locator": "p1", "quote": "关键原句"}]},
    {"slide_number": 2, "layout_index": 1, "narrative_role": "results", "title": "核心实验结果", "bullets": ["1-to-1 绑定原表精确数值与单位"], "figure_id": "fig_01", "seconds": 90, "speaker_notes": "结合图 1 展开机理与对比。", "source_anchors": [{"source_rel": "paper.pdf", "locator": "p2", "quote": "Fig. 1"}]}
  ],
  "omitted_items": ["补充消融细节移入备份"], "backup_qa": [{"question": "鲁棒性边界？", "answer": "见附录表。"}]
}
```
*(每页可选 `figure_id` / `table` / `chart` / `image_rel` / `pdf_crop`，支持 `.svg` 与旋转页 PDF 裁图，可用 `layout_name` 替代 `layout_index`。)*

## 第 3 步：构建、实测微调与独立审计（`build`）

```bash
S=/skills/weekly-skill/scripts/ppt_engine.py
python3 -B "$S" build --spec /app/work/deck-spec.json --index /app/work/material-index.json \
  --case /input/case.json --input /input --work /app/work --output /app/output
python3 -B /app/output/verify_pptx_deck.py /app/output /input
```

1. **OOXML 与数值溯源审计**：核查 `template_integrity.json`（`autofit_free: true`、`template_parts_byte_identical: true`、`all_slides_have_layout_rel: true`、`picture_aspect_ratio_issues: []`）、`content_map.json`（排查 `unsupported_by_slide`）与 `template-adaptation-audit.json`（`batch_consistency`、`micro_refit`、`font_substitution_audit`、`pdf_geometry_summary`）。
2. **版本链与视觉目检**：核查 `versions/v*.pptx`、`change_log.md`、`reproduce.sh`、`template-adaptation-report.md`、`evidence-map.md`，目检 `/app/work/before_after_diff.png` 与 `/app/output/deck_contact_sheet.png`。

## `output_contract` 交付核对清单
- [ ] `/app/output/` 中 `.pptx`（默认 `presentation.pptx`）与 `.pdf` 严格匹配 `output_contract` / `task.md`，封面无 `case_id`。
- [ ] `result.json["status"] == "completed"`、`template_integrity.json` 全绿（零 autofit、母版字节无改、图片无畸变）、`content_map.json` 无未支撑数字。
- [ ] `template-adaptation-audit.json`、`template-adaptation-report.md`、`evidence-map.md`、`versions/`、`reproduce.sh`、`validation.json` 齐全，且 `verify_pptx_deck.py` 返回 `VERIFY PASS`。
