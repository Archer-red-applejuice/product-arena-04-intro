# 引言写作核验报告

- case_id: demo-intro-001
- fail: 0，warn: 0

| 检查项 | 级别 | 结果 |
|-|-|-|
| section_background | PASS | 研究背景段落存在 |
| section_related | PASS | 相关工作段落存在 |
| section_gap | PASS | 研究空白段落存在 |
| section_contribution | PASS | 贡献段落存在 |
| no_empty_phrases | PASS | 空转铺垫模板句 0 处: [] |
| related_grouping | PASS | 相关工作分组/比较维度标记 1 处: ['grouped'] |
| gap_derivation | PASS | 研究空白由已引文献缺口推出 |
| contribution_evidence | PASS | 贡献条目 2 条，其中 2 条与图表/实验证据对应(全文图表 2 处) |
| claim_citation_binding | PASS | 论断句 2 处，其中无引用/无作者判断/无图表证据标注 0 处: [] |
| citation_traceability | PASS | 相关工作+空白段引用编号 [2, 3]，悬空（digest 无对应条目）0 个: [] |

## 材料 digest 校验

| 检查项 | 级别 | 结果 |
|-|-|-|
| related_work_traceability | PASS | 相关工作 3 条，逐条回溯 3 条 |
| comparison_table | PASS | 分组比较表维度 3 / 行 3 |
| gap_basis | PASS | gap 1 条，指向具体限制且可回溯 1 条 |