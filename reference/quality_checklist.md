# 质检清单（提交前逐项过）

## 结构
- [ ] 四段齐全：研究背景 / 相关工作 / 研究空白 / 贡献表述
- [ ] 段首标题含 Introduction / Related Work / Gap / Contributions（或中文对应）
- [ ] 四段顺序承接，非并列拼接

## 内容
- [ ] 背景含具体问题、技术约束、数据规模（非空转句）
- [ ] 相关工作按问题/方法/路线分组，有比较维度词（grouped/compared/versus/……）
- [ ] 每篇工作转述含"结论 + 适用条件 + 局限"三要素
- [ ] 空白句引用具体文献 `[n]` 或标"据我们所知/to the best of our knowledge"
- [ ] 每条贡献指向 Figure/Table/实验编号
- [ ] 论断句有引用或"作者判断/我们认为/本文"标注或本文图表证据

## 材料 digest（起草前，intro.py digest 校验）
- [ ] digest.json 每条相关工作带 ref_id + source.locator + source.quote（可回溯来源）
- [ ] 分组比较表维度≥1 且行≥2
- [ ] 每个 gap 的 from_refs 落在相关工作的 ref_id 内
- [ ] 材料空白时 material_status=blank 且三表留空（pending_human 记待人工，不编造引用）
- [ ] 跑 `python3 "$SKILL_DIR/scripts/intro.py" digest` 得 fail=0

## 引用
- [ ] 每个 `[n]` 在文献表有对应条目
- [ ] 编号与文献表一致（顺序/连续）
- [ ] 无悬挂引用（引用不存在条目）
- [ ] 正文 related/gap 段引用编号可回溯到 digest 的 ref_id

## 合同
- [ ] `output_contract` 字段全部出现在 result.json，缺失显式 null
- [ ] case_id 从 case.json 读入
- [ ] status 诚实（有 warn → partial，有 fail → 修复）

## 产物
- [ ] introduction.md 终稿
- [ ] digest.md 材料 digest（相关工作表 / 分组比较表 / gap 依据）
- [ ] evidence_map.md 贡献—证据对照表
- [ ] verification_report.md 核验报告
- [ ] result.json 含 verification_counts + digest_verification + pending_human + contract_check
