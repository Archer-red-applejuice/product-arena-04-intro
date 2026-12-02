# 引言与相关工作写作 — 四不变式、结构与核验口径

## 数据流

```
/input/case.json + 论文材料(底稿/方法/实验/图表/文献库)
        │  (S0) 结构化  (S0.5) 材料 digest  (S1-S4) Agent 写四段
        ▼
/app/work/{introduction.txt, evidence.json, digest.json}
        │  (S5) intro.py digest → verify → export
        ▼
/app/output/{result.json, introduction.md, digest.md, evidence_map.md, verification_report.md}
```

## 四段结构

| 段 | 不变式 | 关键要求 |
|-|-|-|
| 1 Introduction / 研究背景 | 立得住 | 指向具体问题与脉络，禁空转模板句 |
| 2 Related Work / 相关工作 | 分得清 | 分组+比较维度，每篇"结论+适用条件+局限" |
| 3 Research Gap / 研究空白 | 说得实 | 由已引文献缺口推出 + 说明本文对应 |
| 4 Contributions / 贡献 | 对得上 | 每条贡献 ↔ 图表/实验编号 |

## 核验检查项（intro.py verify）

| 检查 | 级别 | 说明 |
|-|-|-|
| section_background/related/gap/contribution | WARN | 四段是否齐全 |
| no_empty_phrases | FAIL | 空转模板句（"近年来受到广泛关注"等） |
| related_grouping | WARN | 相关工作分组/比较维度标记 |
| gap_derivation | WARN | 空白段含引用 + 推导标记（However/to the best of…） |
| contribution_evidence | WARN | 贡献条目与图表/实验证据对应 |
| claim_citation_binding | WARN | 论断句有引用 / "作者判断"标注 / 本文图表证据 |
| citation_traceability | WARN | 相关工作+空白段 `[n]` 编号可回溯到 digest 的 ref_id |

### 材料 digest 检查项（intro.py digest）

| 检查 | 级别 | 说明 |
|-|-|-|
| related_work_traceability | FAIL/WARN | 每条相关工作带 ref_id + source.locator + source.quote，逐条回溯 |
| related_work_conclusion/conditions/limitation | FAIL/WARN | 三要素齐全；conditions/limitation 可写 not_reported |
| comparison_table | FAIL/WARN | 分组比较表维度≥1 且行≥2 |
| gap_basis | FAIL/WARN | 每个 gap 的 from_refs 落在 related ref_id 内 |
| material_blank_consistency | FAIL | material_status=blank 时三表必须留空（禁止编造引用） |

FAIL 必须修复；WARN 尽量修复。

## 空转模板句（立得住的反例）

- "近年来……受到广泛关注 / 引起了广泛关注 / 发展迅速"
- "随着……的发展 / 进步 / 出现"
- "in recent years / has attracted much attention / widely studied"
- 应改为具体技术约束（"图规模达 10^6 节点时现有方法内存超限"）。

## 断言动词（论断句标记）

shows/demonstrates/finds/indicates/suggests/reports/achieves/outperforms/improves/reduces/表明/证明/发现/显示/指出/报告/实现/达到/优于/超过/降低/提升/显著/首次/率先…

## 空白推导标记（说得实）

However/but/although/while/nevertheless/to the best of our knowledge/据我们所知/然而/但是/仍/尚/依然/仍未/缺乏/未解决/未覆盖/不一致/相互矛盾/存在局限/gap/limitation/open problem…

## 材料 digest（先建表，后起草）

起草前先落 `digest.json`，三张表承载三个不变式的"地基"：

```json
{
  "material_status": "ok | partial | blank",
  "related_works": [{"ref_id":"[2]","work":"GCN (Kipf & Welling, 2017)",
    "conclusion":"…","conditions":"…","limitation":"…",
    "source":{"locator":"materials.md#L2","quote":"…"}}],
  "comparison_table": {"dimensions":["aggregation strategy","scalability","setting"],
    "rows":[{"work":"GCN [2]","aggregation strategy":"…","scalability":"…","setting":"…"}]},
  "gap_basis": [{"gap":"…","from_refs":["[2]","[3]"],"limitation":"…"}]
}
```

- related_works → 分得清（结论/条件/局限 + 真实来源）
- comparison_table → 分得清（同维度分组比较）
- gap_basis → 说得实（每个 gap 指向具体限制）
- material_status=blank → 三表留空，脚本写 pending_human（待人工，不编造）

## 四不变式 ↔ 机制对照

| 不变式 | 机制 |
|-|-|
| 立得住 | 禁空转模板句（no_empty_phrases 检查）+ 具体问题/约束 |
| 分得清 | 材料 digest 分组比较表 + 三要素（结论/适用条件/局限） |
| 说得实 | 空白段引用文献 + 推导标记（gap_derivation 检查）+ gap_basis 指向具体限制 |
| 对得上 | 贡献 ↔ 图表/实验编号（contribution_evidence 检查）+ 引用回溯 digest ref_id |

## 评分对照（100 + GitHub 5）

实际效果40 / 使用增益25 / 创新增益15 / 可靠体验10 / 生态贡献10 / GitHub5。

## 失败模式

- 空转铺垫 → 立不住失分。
- 逐篇摘要拼接、无分组 → 分不清失分。
- 空白凭空而来 → 说不实失分。
- 贡献夸大、无证据对应 → 对不上失分。
- 引用与论断不绑定 → 对不上失分。
