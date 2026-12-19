# 科研绘图文字修正与中英双语排版复核指南（v7.1.0）

先按 [README.md](README.md) 运行离线单元测试与 10 项对抗消融检查。

## 核查要点

1. **文字、数字与科学符号**：打开 `/app/work/audit_sheet.png` 检查每一条 **3× 放大前后对比条**，逐字符核对英文拼写、简体汉字笔画、数字/小数点/正负号、上下标（`CO₂`、`10⁻³`、`L⁻¹`）、希腊字母、单位大小写（`mW` vs `MW`）及限定条件。
2. **语言版本锁与目录洁净**：核对 `/app/output/label_verification.md` 与 `/app/output/` 目录列表，确认仅交付案例要求的单一语言版本图片，无未要求的额外语言副本或临时草稿。
3. **非目标图形保真**：核对 `/app/work/composite_report.json` 与 `/app/output/label_verification.json` 中的 `outside_changed_pixels`、`outside_mae`、`outside_ssim` 与 `protected_mae`，确认原曲线、箭头、图例与坐标零漂移。
4. **独立验收**：运行 `python3 -B /app/output/verify_labels_fix.py /app/output` 确认图片 SHA-256、标签核验表与 `result.json` 一致通过。
