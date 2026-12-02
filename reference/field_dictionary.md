# 字段字典

## result.json 顶层

| 字段 | 类型 | 说明 |
|-|-|-|
| case_id | string | 从 /input/case.json 读入，unknown 兜底 |
| status | enum | ok / partial / blocked |
| summary | object | fail/warn/contributions/empty_phrases/gap_derived + digest{material_status,n_related_works,n_traceable,n_dimensions,n_gaps,fail,warn} |
| sections | object | 四段 present 布尔 + 标题/分组/推导来源 |
| contributions | array | {contribution, evidence, citation} |
| verification_counts | object | sections_total/sections_complete/empty_phrases/gap_derived/contributions/fail/warn + digest 计数（n_related_works/n_traceable/n_dimensions/n_gaps/n_gaps_traceable/digest_fail/digest_warn） |
| contract_check | object | contract_total / contract_covered |
| uncertainty | array | 未决点 |
| change_records | array | 版本边界 |
| verification | array | 逐项核验 findings |
| digest_verification | array | digest 逐项核验 findings |
| pending_human | array | 待人工补充项（材料空白等） |
| artifacts | object | introduction/digest/evidence_map/verification_report 相对路径 |

## work/ 中间文件

| 文件 | 说明 |
|-|-|
| case_id.txt | 只含 case_id 一行 |
| introduction_final.txt | 四段终稿 |
| evidence.json | {evidence_ids[], contributions[{contribution,evidence,citation}]} |
| digest.json | 材料 digest（related_works/comparison_table/gap_basis） |
| digest_verification.json | digest 输出（fail/warn/findings/pending_human） |
| verification.json | verify 输出（fail/warn/findings/sections/empty_phrases/gap_derived） |
| contract.json | 运行时 output_contract 字段（Agent 写入） |
| uncertainty.json / change_records.json | 未决/版本边界 |

## evidence.json.contributions 条目

| 字段 | 说明 |
|-|-|
| contribution | 贡献表述原文 |
| evidence | 对应图表/实验编号（Figure 3 / Table 2） |
| citation | 引用 `[n]` |

## 检查级别

| 级别 | 含义 |
|-|-|
| PASS | 达标 |
| WARN | 建议修复（分组/贡献对应/空白推导不充分/论断无来源） |
| FAIL | 必须修复（空转模板句 / 来源不可回溯 / gap 悬空 / blank 却编造引用） |
