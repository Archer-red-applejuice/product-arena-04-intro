# 引言与相关工作写作 Skill

撰写可直接进入论文的引言与相关工作：研究背景、相关工作分组比较、研究空白推导、贡献表述与引用覆盖。落实四不变式 **立得住 / 分得清 / 说得实 / 对得上**。

## 目录结构

```
SKILL.md                技能入口（硬规则 + 七阶段工作流 + 输出契约）
scripts/intro.py        analyze / digest / verify / export / selftest 五子命令
templates/              result.template.json / digest.template.json schema
examples/               输入样例
reference/              字段字典 / schema / 质检清单 / 排障
demo/                   端到端案例（含流水线产物）
```

## 快速开始

```bash
# SKILL_DIR 指向本 Skill 根目录（运行时由平台注入；本地开发在 Skill 根目录 export SKILL_DIR=$PWD）
python3 "$SKILL_DIR/scripts/intro.py" analyze   <introduction.txt> <workdir>
python3 "$SKILL_DIR/scripts/intro.py" digest    <digest.json> [digest_verification.json]
python3 "$SKILL_DIR/scripts/intro.py" verify    <introduction.txt> <evidence.json> [verification.json] [digest.json]
python3 "$SKILL_DIR/scripts/intro.py" export    <workdir> <outdir>
python3 "$SKILL_DIR/scripts/intro.py" selftest
```

## 结果

`export` 产出 `introduction.md`（终稿）、`digest.md`（材料 digest：相关工作表/分组比较表/gap 依据）、
`evidence_map.md`（贡献—证据对照表）、`verification_report.md`（核验报告）、
`result.json`（含 output_contract 字段 + case_id + verification_counts + digest_verification + pending_human + contract_check）。
