# 学术演示稿模板适配引擎（`slide-template-adapter` v8.0.0）

## 好任务
研究者需要将已有演示稿批量迁入会议或机构指定模板（常伴随 4:3 ↔ 16:9 画布比例变化、深浅主题切换、固定页眉/页脚横幅、文字越框、静默 autofit 缩字与图片畸变），或直接基于论文 PDF、数据表与实验图套用目标模板新建整册演示稿。核心难点在于既要**真实继承目标模板的母版、版式与占位符**（字节级零改写模板 XML 且零静默 autofit），又要高效提取论文原图、确保每一处科学数值均可溯源且无重复堆砌、并通过独立 OOXML 与渲染几何复核。

## 好作品
本 Skill 采用 `init → deck-spec.json → build + verify` 确定性闭环（入口 [SKILL.md](SKILL.md)，完整规则与字段见 [references/domain-rules.md](references/domain-rules.md)），由 `ppt_engine.py`、`adapter.py`、`geometry.py`、`v8_enhancements.py`、`native_deck.py`、`evidence.py` 与 `core_guardrails.py` 协同分工：
1. **智能版式选择、混合占位符继承与零静默缩字**：封面优先匹配 `Title Slide` 副标题版式，图文页智能匹配图片占位符；对象多于占位符时先将核心正文绑入原生占位符并清理多余空占位符（杜绝幽灵空框）；保存前自动剥离 `<a:normAutofit>`/`<a:spAutoFit>` 改为 `<a:noAutofit>`，消除静默缩字变形，同时强制核验 `template_xml_changed == []`。
2. **2D 非侵入式页眉探测、全对象对比度自适应与单次安全微调**：有 LibreOffice+PyMuPDF 时实测母版/版式真实页眉页脚边界（无渲染器时平滑回退 XML 探测）；深浅翻色覆盖文本框、卡片/组合、背景图 `blipFill`、母版 `txStyles` 与透明单元格表格（仅 WCAG < 3.0 翻色）；对标题/正文/表头/表体实测 PDF 字形框执行至多 1 轮有界微缩（未严格降溢出自动回退）；完整保留原生图表与内嵌 `.xlsx`（负值柱安全）、合并表、裁切图、`.svg` 光栅化、旋转 PDF 裁图、跨页内部链接与讲稿。
3. **自动论文切图、科学数值溯源与独立 OOXML 审计**：`init` 自动以 220 DPI 检测并去图注裁剪输入 PDF 插图（`/app/work/auto_figures/fig_XX.png`，模式 B 直接填 `"figure_id": "fig_01"`）；每次成功构建自动落盘 `content_map.json`（逐页核验正文/表格/讲稿科学数值的源材料溯源率与未支撑项）、`template_integrity.json` 与 `independent_audit.json`（独立核验零 autofit、每页版式关系、`slidenum` 域、嵌入图片纵横比畸变 `<= 8%` 与母版/版式/主题字节 SHA-256 零改写），并归档 `versions/v0_start.pptx..vK.pptx`、`change_log.md` 与 `reproduce.sh`。

### 与基础 Agent / 通用工具的能力对照
| 维度 | 基础 Agent / 手动复制粘贴 | `slide-template-adapter` v8.0.0 |
|---|---|---|
| 母版继承与零 autofit | 贴满自由文本框、遗留空框、隐式 autofit 缩字 | 封面/图文智能选版 + 混合占位符继承 + 剥离 autofit + 字节级母版不变校验 |
| 论文插图与科学严谨性 | 手工猜坐标截错图、无数字核对、封面误印 `case_id` | 220-DPI 自动 PDF 切图 (`figure_id`) + `content_map.json` 逐页数值溯源 |
| 跨比例、深浅主题与畸变 | 4:3/16:9 越框压扁、深底黑字、图片拉伸 | 2D 页眉避让 + 卡片/透明表翻色 + 单次防回退微调 + 图片纵横比畸变审计 |
| 批量一致性与版本复现 | 无整册一致性、无回退版本链 | `batch_consistency` + 活跃字体替换审计 + `versions/` + `change_log.md` + `reproduce.sh` |

## 好效果
- **全量离线单元测试与 6 项对抗消融**：在本目录执行 `python -B -m unittest discover -s tests -v`（覆盖封面选版、3 对象入 2 占位符零幽灵框、深色模板透明表与模式 B 翻色、高页眉避让、`<a:normAutofit>` 剥离与 `template_integrity.json` 全绿、PyMuPDF 自动论文 PDF 切图与 `figure_id` 嵌入、`content_map.json` 数值溯源检出未支撑数字、多版本递增归档 `v1/v2` 与 `reproduce.sh`、SVG/旋转 PDF/4:3↔16:9 缩放/图表工作簿/合并表/内部超链接与活跃字体审计）及 `benchmarks/run_ablation.py`（6/6 护栏探针），全部实测通过。
- **适用边界与已知限制**：需要标准可打开的 `.pptx` 模板；组合图/3D 特效图需人工复核；缺少 LibreOffice/PyMuPDF 时渲染预览、自动 PDF 切图与 PDF 几何审计自动平滑降级为 XML 探测并如实告警；本地测试仅验证工程能力，平台固定 3 案例与白板对照由组织方独立评测。
