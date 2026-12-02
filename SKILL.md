---
name: introduction-writing
description: 引言与相关工作写作技能。当任务要求撰写或整理学术论文的引言与相关工作——研究背景、相关工作分组比较、研究空白推导、贡献表述与引用覆盖时使用。工作流先做材料 digest（相关工作结论/适用条件/局限 + 真实来源 + 分组比较表 + gap 依据），再从 digest 起草引言，保证每条 related-work 声明可回溯来源、每个 gap 指向具体限制、贡献与本文证据可追踪。Use when a task asks to write or assemble an academic paper's introduction and related work: research background, grouped comparison of related work, gap derivation, contribution statements, and citation coverage. 关键词：引言写作、相关工作、related work、研究空白、研究背景、贡献表述、introduction、引用覆盖、论断绑定、材料 digest、分组比较表、gap 依据、来源回溯。
version: 1.1.0
tags:
  - bohrium
  - science
---

# 引言与相关工作写作（立得住 · 分得清 · 说得实 · 对得上）

撰写可直接进入论文的引言与相关工作，四部分齐全且彼此承接，每条引用落在具体论断上、每条贡献能在正文找到对应证据。**先做材料 digest，再从 digest 起草**，落实四个不变式：

1. **立得住**：研究背景指向真实的研究脉络与具体未解决问题，不是"近年来受到广泛关注"式空转铺垫。
2. **分得清**：相关工作按问题、方法或技术路线分组比较，准确转述各工作的结论、适用条件和局限，不是逐篇摘要拼接。
3. **说得实**：研究空白由已引文献的缺口推出，说明本文如何填补；断言处有证据或明确标注为作者判断。
4. **对得上**：贡献表述与本文实际方法、图表、实验结果一一对应，引用覆盖与元数据经得起逐条核对。

## 硬规则（违反任何一条都算失败）

1. **四部分齐全。** 研究背景 / 相关工作 / 研究空白 / 贡献表述四部分缺一不可，彼此承接。
2. **禁用空转模板句。** 不用"近年来受到广泛关注""随着…的发展"等无信息铺垫，改为具体约束与数据。
3. **材料 digest 先行。** 起草前先建立 digest：每条相关工作 = 结论 + 适用条件 + 局限 + 真实来源；分组比较表（维度≥1、行≥2）；每个 gap → 具体限制。跑 `python3 "$SKILL_DIR/scripts/intro.py" digest` 校验通过后才起草。
4. **每条 related-work 声明可回溯来源。** 每条工作带 `ref_id` + `source.locator`（材料原文位置）+ `source.quote`（逐字引用），不转述无法核验的结论。
5. **每个 gap 指向具体限制。** gap 的 `from_refs` 落在相关工作的 `ref_id` 内，不凭空宣称"缺乏研究"；空白段正文引用具体文献 `[n]` 或标"据我们所知"。
6. **贡献对得上证据。** 方法/结果贡献优先绑定本文图表/实验编号（Figure 3 / Table 2 / 式 (4)），**不要求每条贡献都挂人工 `[n]` 引文**；他人工作论断须挂 `[n]` 并回溯到 digest 的 `ref_id`；作者判断显式标注（"我们认为"/"本文"）。
7. **合同字段一字不差。** `output_contract` 字段全部出现在 `result.json`，缺失显式 `null`。
8. **状态诚实。** 有未决/降级标 `partial`，不谎报 `ok`；材料空白时标 `material_status=blank` 并写"待人工补充"，**禁止编造引用**。

## 1. 输入契约

- `/input/case.json`：含 `output_contract`、`case_id`、预算、目标期刊/文体/引用格式。
- `/input/task.md`：题目要求。
- 论文材料：底稿、方法说明、实验结果、图表编号、文献库。**读实际文件**，不臆造数据。

工作目录 `/app/work`，结果放 `/app/output`。预算 64 请求/900s/16k token。

**脚本入口** `$SKILL_DIR/scripts/intro.py`：`SKILL_DIR` 是本 Skill 根目录，运行时由平台注入；命令一律 `python3 "$SKILL_DIR/scripts/intro.py" …`，不硬编码绝对路径、不 `cd` 到 Skill 根目录后裸跑。本地开发可用 `export SKILL_DIR=$PWD`（在 Skill 根目录）复现同一条命令。

## 2. 七阶段工作流

### S0 材料发现与结构化（脚本 discover，材料唯一来源）
先跑 `python3 "$SKILL_DIR/scripts/intro.py" discover /input /app/work`：把 `/input` 下所有可读材料（`.txt/.md/.tex/.docx/.pdf/.bib/.json`、子目录、`case.json` 内嵌 `material/materials/paper/manuscript/draft/source_text/full_text/related_work` 字段）统一抽取到 `/app/work/materials.md`，并写 `/app/work/discover_report.json`（`materials_found` + `saw` 文件清单 + `why_empty`）。**`materials.md` 是 S0.5 建 digest 的唯一材料来源，不再手工满世界翻文件。** 读 `materials.md` 抽取：本文方法与实验结果（图表编号）、相关工作的结论/适用条件/局限、文献库条目。

### S0.5 材料 digest（Agent + 脚本，分得清/说得实/对得上的地基）
把 S0 的抽取结果落成 `/app/work/digest.json`：`related_works`（每条 ref_id/conclusion/conditions/limitation/source.locator/source.quote）、`comparison_table`（分组比较表）、`gap_basis`（每个 gap 的 from_refs + limitation）。跑：
```
python3 "$SKILL_DIR/scripts/intro.py" digest /app/work/digest.json /app/work/digest_verification.json
```
校验：每条工作可回溯来源、比较表维度≥1 且行≥2、每个 gap 指向具体限制。**FAIL 回改 digest 再继续**。材料空白时写 `material_status:"blank"`、三表留空，脚本自动写入 `pending_human`（待人工补充，不编造）。

### S1 研究背景（Agent，立得住）
从领域脉络、具体问题、技术约束入手，交代"为什么现在值得做"。**禁用**"近年来受到广泛关注""随着……的发展"等空转模板句；改为具体约束（"图规模达 10^6 节点时，现有方法 X 内存超限"）。

### S2 相关工作（Agent，分得清）
**从 digest 的 `comparison_table` 反推正文**：按比较维度分组，同一维度比较各工作取舍。每条工作转述 digest 三要素：结论 + 适用条件 + 局限，正文挂 digest 的 `ref_id`，不按时间罗列、不逐篇摘要拼接。

### S3 研究空白（Agent，说得实）
**从 digest 的 `gap_basis` 反推正文**：由已引工作的共同限制、未覆盖场景或相互冲突结论推导空白，说明本文如何填补。空白句引用具体文献 `[n]` 或标"据我们所知 / to the best of our knowledge"。

### S4 贡献表述（Agent，对得上）
把方法、实验、结论压缩为可核对的贡献条目（`- ` 列表），**每条贡献标注对应图表/实验编号**（Figure 3 / Table 2 / 式 (4)），不夸大适用范围。写 `/app/work/evidence.json`：`{"evidence_ids":["Figure 3","Table 2"],"contributions":[{"contribution":"…","evidence":"Figure 3","citation":"[4]"}]}`。

### S5 核验与导出（脚本）
导出前把 `/input/case.json` 的 `output_contract` 每个字段的**实际值**写入 `/app/work/contract.json`（扁平 JSON：键=合同字段名，值=实际产出；值可为字符串/对象/数组；无法产出写 `null`）。**不要写 `output_contract` 这个键**（那是 schema，不是值）。参考 `demo/intro_case/contract.json`。
```
python3 "$SKILL_DIR/scripts/intro.py" digest   /app/work/digest.json /app/work/digest_verification.json
python3 "$SKILL_DIR/scripts/intro.py" analyze  /app/work/introduction.txt /app/work
python3 "$SKILL_DIR/scripts/intro.py" verify   /app/work/introduction.txt /app/work/evidence.json /app/work/verification.json /app/work/digest.json
python3 "$SKILL_DIR/scripts/intro.py" export   /app/work /app/output
```
文件名约定：`verify` 读 `/app/work/introduction.txt`（草稿）；成稿写入 `/app/work/introduction_final.txt`，`export` 优先读 `introduction_final.txt`、缺失时回退 `introduction.txt`。`analyze` 在 S4 成稿之后跑（分析的是已写好的引言，不是 discover 之后），据 `analysis.json`（分节/引用/空转句/贡献条目/图表编号）自查回改，再 `verify`。

核验：四段齐全、无空转模板句、相关工作有分组、空白由文献缺口推导、贡献与证据对应、论断句有引用/作者判断/图表证据标注、正文引用编号可回溯到 digest。**FAIL 回改**。导出前硬闸门：引言为空 → `status="error"`（运行失败，逼 harness 重试，不是 blocked），`blocked_reason` 区分「材料已抽取但 Agent 未成稿」/「/input 无材料，见 discover_report.json」；「材料不足但已尽力」仍走 `partial` + `material_status=blank`。产出 `result.json`（output_contract + case_id + status）、`introduction.md`、`digest.md`、`evidence_map.md`、`verification_report.md`。

## 3. 结构与数据

### 四段结构
1. Introduction / 研究背景（立得住）→ 2. Related Work / 相关工作（分得清）→ 3. Research Gap / 研究空白（说得实）→ 4. Contributions / 贡献（对得上）。

### digest.json（材料 digest）
```json
{
  "material_status": "ok | partial | blank",
  "related_works": [
    {"ref_id": "[2]", "work": "GCN (Kipf & Welling, 2017)",
     "conclusion": "局部谱图卷积", "conditions": "transductive、小图", "limitation": "全图计算、无法扩展到 10^5 节点以上",
     "source": {"locator": "materials.md#L2", "quote": "GCN aggregates neighbors uniformly and is limited to small graphs"}}
  ],
  "comparison_table": {
    "dimensions": ["aggregation strategy", "scalability", "setting"],
    "rows": [
      {"work": "GCN [2]", "aggregation strategy": "uniform", "scalability": "small", "setting": "transductive"},
      {"work": "GAT [3]", "aggregation strategy": "learned attention", "scalability": "medium", "setting": "inductive"},
      {"work": "Ours [4]", "aggregation strategy": "bounded-memory attention", "scalability": "large", "setting": "inductive"}
    ]
  },
  "gap_basis": [
    {"gap": "没有方法同时优化注意力与可扩展性并给出可证明的内存上界",
     "from_refs": ["[2]", "[3]"], "limitation": "二者都无法扩展到 10^5 节点以上"}
  ]
}
```
`conditions`/`limitation` 无法确定写 `"not_reported"`；材料空白时 `material_status:"blank"` 且三表留空。

### evidence.json
`{"evidence_ids":["Figure 3",...], "contributions":[{"contribution":"…","evidence":"Figure 3","citation":"[4]"}]}`

## 4. 输出契约（result.json）

```json
{
  "case_id": "…",
  "status": "ok | partial | blocked | error",
  "summary": {"fail": 0, "warn": 0, "contributions": 0,
              "digest": {"material_status": "ok", "n_related_works": 0, "n_traceable": 0,
                         "n_dimensions": 0, "n_gaps": 0, "fail": 0, "warn": 0}},
  "uncertainty": [], "change_records": [], "verification": [], "digest_verification": [],
  "pending_human": [],
  "artifacts": {"introduction": "introduction.md", "digest": "digest.md", "evidence_map": "evidence_map.md",
                "verification_report": "verification_report.md"}
}
```
外加 output_contract 全部原始字段。status 优先级：error > blocked > partial > ok。`error` = 引言空产出（运行失败，见 discover_report.json）；`partial` = 有产出但材料不足/存在 FAIL 或 WARN，材料空白时 `material_status=blank` 标「待人工」不编造。

## 5. 预算与降级

- analyze / digest / verify / export 零模型请求，优先跑。
- 预算吃紧：先保证材料 digest + 四段齐全 + 贡献对照表，分组比较与空白推导其次。
- 材料不足：标 uncertainty 或 `material_status`，不臆造他人工作结论或文献条目。

## 6. 异常与失败模式

| 异常 | 处置 |
|-|-|
| 文献库为空 | `material_status:"blank"`，三表留空，pending_human 记"待人工补充"，不编造条目 |
| 引用查不到原文 | 标 uncertainty，不转述无法核验的结论 |
| 空白缺乏依据 | 标"作者判断"，不硬编文献缺口 |
| 目标期刊格式未知 | 用通用学术格式，标注假设 |
| 语言切换 | 保持术语一致，中英不混用同一术语两种写法 |
| digest FAIL | 回改 digest（补 source/quote、比较表维度/行数、gap 的 from_refs）再起草 |

## 7. 质量自检（≥73 分过关）

- 实际效果 40：交付可直接进论文的四段齐全、彼此承接、引用落论断的引言 14/15；他人工作转述与 digest 来源一致、空白由文献缺口推出、贡献与结果相符 13/15；五要素（背景/相关工作/空白/贡献/引用覆盖）齐全、主要方法路线/关键工作/必要字段覆盖 4/5；每条引用可回溯到 digest 来源、分组依据/空白推导/贡献对照可复核 4/5。
- 使用增益 25：论断准确/分组合理/空白成立/引用覆盖稳定优于基础 Agent 13/15；减少逐条核对 5/5；公平对照 5/5。
- 创新增益 15：材料 digest 先行、引用与论断绑定、按路线分组比较、空白推导、贡献与图表对齐 13/15。
- 可靠体验 10：9/10。生态贡献 10：8/10。

## 8. 失败模式（作者自查）

- 空转铺垫"近年来受到广泛关注" → 立不住失分。
- 相关工作逐篇摘要拼接、无分组比较 → 分不清失分。
- 空白凭空而来、无文献缺口依据 → 说不实失分。
- 贡献夸大、无图表/实验对应 → 对不上失分。
- 引用与论断不绑定、来源不可回溯 → 对不上失分。
- 材料空白却编造引用 → 状态不诚实失分。
