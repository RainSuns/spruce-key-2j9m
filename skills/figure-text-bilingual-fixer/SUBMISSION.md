# 科研绘图｜G04 文字修正与中英双语排版（`figure-text-bilingual-fixer` v7.1.0）

## 好任务
科研论文配图与技术路线图在返修或中英切换时，常见四类高频需求：复杂生物/机理图局部错字定点修正（如 `MAPs→MMPs`）、整张算法流程图按确认词表全量转中文/双语、横版流程图多处文字与公式/上下标精修、以及长标题重排与冗余阈值干净删除。核心痛点在于：直接全画布重绘复杂图容易漂移非目标曲线、引导线与未列出文字；局部手猜框回贴若存在 1–3px 偏移或窄框裁切，反而会把模型改对的新字裁坏；而对 30+ 词条流程图做二轮整图重掷又容易“修好一处、改坏两处”。本 Skill 专攻中英及双语科研光栅图的文字修正与零漂移交付，不自造未授权术语翻译，也不擅自删减科学限定语。

## 好作品
本 Skill 基于实证高分 `v4.0.0` 架构精修升级为 `v7.1.0`（入口 [SKILL.md](SKILL.md)，规则与提示词见 [references/domain-rules.md](references/domain-rules.md)），采用 `init → 生图模型主轨改图与零漂移保护 (composite / Pass-2 锁框) → 3× 放大目检 + mark-verified + build + verify` 三步确定性闭环：
1. **智能初始化与资源透传 (`init`)**：完整保留 `environment/resources.yaml` 环境变量指引（仅脱敏字面密钥）、自动从 `capability_scope.json`/`task.md` 预填 `requested_language_mode`、按词表规模自动路由默认 `edit_mode`（`<8` 词条用 `model_composite`，`>=8` 词条用 `model_full_canvas`），并完整透传最多 200 条词表与坐标参考网格。
2. **生图模型主轨 + 零漂移配准回贴 (`composite` / `guard-composite`)**：明确要求对所有栅格科研图优先直接输入干净原图调用平台生图模型；内置 **±4px 全局平移配准**、**2px 中值边缘色温对齐**（抗深色边框/引导线干扰）、**`diff_threshold=22` 自动变化区检测**（兼顾浅灰阈值删除与扩展长标题）与 **4px 外圈裁切告警（`clipped_box_warnings`）**，数学保证框外 `outside_changed_pixels == 0`；整图流程图支持 **Pass-2 锁框修补**（以 Pass 1 为底、仅回贴 Pass 2 局部修好的 1–3 个缺陷框，100% 锁死其余已译对节点）。
3. **3× 放大目视审计、一键核验与洁净交付 (`mark-verified` + `build` + `verify`)**：无论局部回贴还是整图 `model_full_canvas` 均自动生成含顶部保真横幅与 3× 放大前后对比条的 `audit_sheet.png`；提供 `mark-verified` 批注命令消除 30+ 词条手改 JSON 摩擦；词表强核验支持长标签换行空白容错；自动清理 `/app/output/` 草稿与错误语言副本并输出 `labels_check.json`、`label_verification.json`、`label_verification.md` 与 `result.json`（含 `non_target_fidelity`）。无生图模型时提供兼容跨 OS 字体等价、逐字 CJK+公式混合回退、暗底自适应白字、边框保护与竖排旋转的 `typeset.py` 紧急兜底。

## 好效果
- **本地离线单元与消融验证**：在本目录执行 `python -B -m unittest discover -s tests -v` 与 `benchmarks/run_ablation.py`，完整验证了 `resources.yaml` 环境变量保留与 60 词条无截断透传、±2px 平移配准+中值环防边框晕影+4px 边墨裁切告警、浅灰阈值删除自动检测（`diff_threshold=22`）、30 词条全画布换行容错+Pass-2 锁框+`mark-verified`+自动 3× 审计裁图、以及兜底 `typeset.py` 的跨 OS 字体等价/混合 CJK+上下标/暗底自适应与 90° 竖排等场景，全部测试与消融探针通过。
- **适用边界与已知限制**：本 Skill 依赖平台生图模型完成高质量文字重绘与背景修复；若运行环境无生图模型，兜底 `typeset.py` 仅适用于纯色或已去字底图，不适合复杂纹理背景上的手绘公式重绘；以上仅为本地离线验证，平台固定隐藏案例由组织方独立评测。
