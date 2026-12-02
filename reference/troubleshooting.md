# 排障手册

## 脚本

| 症状 | 原因 | 处置 |
|-|-|-|
| `analyze` 无输出/空 | introduction.txt 路径错 | 用绝对路径 /app/work/... |
| `digest` FAIL | digest.json 缺 source/quote、比较表维度/行数不足、gap from_refs 悬空 | 回改 digest（见"内容"表） |
| `verify` 段缺失误报 | 标题未命中正则 | 标题用 `## N Introduction` 编号形式或含 Introduction/Related Work/Gap/Contribution 关键词 |
| `export` status=blocked | introduction_final.txt 为空 | S4 先写终稿再 export |
| 控制台乱码 | 终端 GBK | 用 `python3` 且重定向到文件读 JSON，勿在 GBK 终端直接看中文 |

## 内容

| 症状 | 原因 | 处置 |
|-|-|-|
| no_empty_phrases FAIL | 写了"近年来受到广泛关注"等 | 改为具体约束 + 数据 |
| gap_derivation WARN | 空白段无引用或推导标记 | 补 `[2,3]` 与 However/to the best of |
| contribution_evidence WARN | 贡献未指图表 | 补 Figure/Table 编号 |
| claim_citation_binding WARN | 论断句无来源 | 补 `[n]`、或"作者判断/我们认为/本文"、或本文图表证据（Figure/Table） |
| related_grouping WARN | 相关工作平铺 | 加分组词 grouped/compared/versus + 同维度比较 |
| citation_traceability WARN | 正文 `[n]` 无 digest 对应条目 | 补 digest.related_works 的 ref_id 或改正文编号 |

## 材料 digest

| 症状 | 原因 | 处置 |
|-|-|-|
| related_work_traceability FAIL | 缺 source.locator/quote | 补材料原文位置与逐字引用 |
| related_work_conditions/limitation WARN | 三要素不全 | 补结论/适用条件/局限，无法确定写 not_reported |
| comparison_table FAIL | 维度<1 或行<2 | 补比较维度与至少 2 行 |
| gap_basis FAIL | from_refs 悬空或缺 limitation | from_refs 指向 related ref_id 内 + 补具体限制 |
| material_blank_consistency FAIL | 标 blank 却写了三表内容 | 清空三表，material_status=blank 交人工 |

## 合同

| 症状 | 处置 |
|-|-|
| contract_covered < contract_total | 检查 contract.json 是否写入 output_contract 字段 |
| result.json 缺 case_id | 先写 /app/work/case_id.txt |
