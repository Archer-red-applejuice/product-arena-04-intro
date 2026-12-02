# 引言写作 demo

端到端案例：GAT 论文引言四段（背景 / 相关工作 / 空白 / 贡献），展示材料 digest、分析、核验、导出全流程。

## 复现

```bash
# 在 Skill 根目录运行（本地开发可 export SKILL_DIR=$PWD；运行时 SKILL_DIR 由平台注入）
python3 "$SKILL_DIR/scripts/intro.py" digest   demo/intro_case/digest.json demo/intro_case/digest_verification.json
python3 "$SKILL_DIR/scripts/intro.py" verify   demo/intro_case/introduction.txt demo/intro_case/evidence.json demo/intro_case/verification.json demo/intro_case/digest.json
python3 "$SKILL_DIR/scripts/intro.py" export   demo/intro_case demo/intro_case/out
```

## 输入

- `case.json`：output_contract（introduction/evidence_map/verification_report/sections）
- `materials.md`：材料原文（相关工作的结论/条件/局限 + 逐字引用依据）
- `digest.json`：材料 digest（related_works / comparison_table / gap_basis）
- `introduction.txt`：四段引言终稿
- `evidence.json`：贡献—证据对照（Figure 3 / Table 2）

## 输出（流水线生成）

- `digest_verification.json`：digest 核验（fail=0，n_related_works=3，n_traceable=3）
- `verification.json`：核验结果（fail=0，gap_derived=true，citation_traceability 无悬空）
- `out/result.json`：最终结果（含 verification_counts + digest_verification + pending_human + contract_check）
- `out/introduction.md`：引言终稿
- `out/digest.md`：材料 digest（相关工作表 / 分组比较表 / gap 依据）
- `out/evidence_map.md`：贡献—证据对照表
- `out/verification_report.md`：核验报告
