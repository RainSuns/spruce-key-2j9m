---
name: figure-series-style-unifier
description: >-
  Unify multi-figure scientific series (G01) across drawing style, vector asset
  reuse, role-separated palette, typography, stroke weights, corner radii, and
  canonical terminology. Supports Path A lossless SVG restyling (protecting
  supplied <symbol> icon fidelity and avoiding icon-text overlap or color
  collapse), Path B vector composition, Path C image-model backfill, incremental
  config inheritance, programmatic SVG geometry audits, and output_contract
  delivery.
license: MIT
metadata:
  version: "7.5.0"
  compatibility: "Python 3.9+ stdlib (optional rsvg-convert / resvg / cairosvg / PyMuPDF / Pillow)"
---

# 科研绘图｜G01 系列图素材与风格统一（v7.5.0）

> 预算护栏：**64 请求 / 900 秒 / 16,384 tokens**。保持 `/input` 只读，禁止在纯文本容器内编造“目视查看 PNG 接触表”等假视觉操作，改用引擎内置的**确定性 SVG 几何与渲染一致性审计**验证质量；细则见 [references/domain-rules.md](references/domain-rules.md)。

## 四条硬红线
1. **指定素材原样保真复用**：供给矢量素材（如 `sample_tube.svg`、`incubator.svg`、`plate_reader.svg`）以 `<defs><symbol overflow="visible">` 注入 `<use>`，**默认保护 `<symbol>` 内部多色层次、描边与圆角不被全局改色压扁**，绑定框自动避让底部 `<text>` 标签防止重叠，并按 `required_counts` 逐图核对数量。
2. **分角色色板锁定，杜绝颜色坍塌**：将色板拆分为 `background`、`text_ink`、`connector_ink`（含 `<marker>` 箭头）、`card_surface` 与 `chromatic_pool` 五角色；浅色卡片不坍塌为白底、中性灰文字与连线不染成高饱和色、自动阻断 `fill == stroke` 隐形描边。
3. **科学内容、布局与术语零破坏**：严禁丢失任何数值、单位大小写、符号、箭头或节点拓扑；`terms.csv`（含倒序表头与 `;`/`|` 多别名）采用单遍防二次替换，并对经 `terms.csv` 授权的单位规范化（如 `10 ml → 10 mL`、`37 C → 37 °C`）放行 `panel_check`。
4. **真可复用配置与契约精准落盘**：`style_config.json` 自动记录全部实际生效的 `color_remapping` 与 `role_palette`，`asset_mapping.json` 记录实际解析的 `asset_bindings` 与 `counts_by_figure`，严守 `case.json` 的 `output_contract`（支持平铺/嵌套路径及目录路径）。

---

## 第 1 步：全量盘点与输入审读（`init`）

```bash
SKILL_DIR="${SKILL_DIR:-/skills/weekly-skill}"
python3 -B "$SKILL_DIR/scripts/series_style_engine.py" init \
  --case /input/case.json --input /input --work /app/work --output /app/output
cp /app/work/series-spec.starter.json /app/work/series-spec.json
```

**切忌直接照抄 starter 盲跑！** 必须先读 `/app/work/corpus-digest.md`（完整透传 `task.md`、`output_contract`、各面板 `slots`/`fonts`/`font_sizes`/`strokes`/`rx`/`colors`/`markers`/`texts`、素材清单与术语表）：
- 核对 `main_svgs_detected` 与 `asset_svgs_detected`（同目录素材/主图已自动分流）及 `missing_required_figures`；
- 在 `/app/work/series-spec.json` 中补充需要显式锁定的 `protected_by_file`、`preserved_scientific_items`、自定义 `color_remapping`（如有特定语义色要求）与 `asset_bindings`（当自动匹配未覆盖特殊槽位时）；
- 若为“增量新增/替换单图”场景，先用 `inherit-config` 不可变继承锁定配置：
  ```bash
  python3 -B "$SKILL_DIR/scripts/series_style_engine.py" inherit-config \
    --style /input/style_config.json --mapping /input/asset_mapping.json \
    --out-style /app/work/style_config.json --out-mapping /app/work/asset_mapping.json \
    --spec /app/work/series-spec.json
  ```

---

## 第 2 步：按场景三路径执行（`build`）

| 路径 | 适用情形 | 配置字段与核心能力 |
| :--- | :--- | :--- |
| **Path A（现有 SVG 统一）** | `/input` 已提供系列 SVG（如 `series_a/b/c.svg`） | 填 `target_svgs`；自动内联 `<image href="*.svg"/>`、剥离/内联 CSS `<style>`、绑定 `<symbol>/<use>`、分角色锁色与字体/线宽/圆角、执行端到端 `raw_svg → out_svg` 零丢字守卫，并经 `rsvg-convert/resvg/cairosvg/pymupdf` 输出 PNG 预览。 |
| **Path B（新建矢量图）** | 契约要求新增结构化流程图/示意图 | 填 `compose_figures`（`layout` / `objects` / `arrows`），直接按锁定 `style_tokens` 与共享 `<symbol>` 生成可编辑 SVG + PNG。 |
| **Path C（外部生图回填）** | 缺失契约图需生图模型绘制或输入为位图 | 首次 `build` 自动生成 `/app/work/image_model_requests.json`（含锁风格 Prompt 与 `--ref`）；生成后写入 `external_figures` 重跑 `build` 合规交付。 |

```bash
python3 -B "$SKILL_DIR/scripts/series_style_engine.py" build \
  --spec /app/work/series-spec.json --case /input/case.json \
  --input /input --work /app/work --output /app/output
```

---

## 第 3 步：确定性几何审计与独立终验（`verify`）

```bash
python3 -B /app/output/verify_series_style.py /app/output
```

逐项检查 `validation.json` 与 `style_config.json` 中的 `consistency_audit`（无需假装肉眼看图）：
- `uniform_font_family == true`、`remaining_style_blocks == []`、`off_palette_colors_by_panel == {}`、`remaining_source_terms == {}`；
- `visual_geometry_audit.passed == true`（零 `fill==stroke`、零文字超出 `viewBox`、零 `<use>` 图标与 `<text>` 重叠）；
- `asset_count_audit.passed == true` 且 `verify_series_style.py` 输出 `VERIFY PASS`；如有告警仅针对具体条目定向微调 `series-spec.json` 重跑（最多 2 轮）。
