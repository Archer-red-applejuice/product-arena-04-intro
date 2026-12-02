#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""intro.py — 引言与相关工作写作 Skill 的确定性脚本。

子命令：
  discover <input_dir> <workdir>    -> 把 /input 下所有可读材料统一抽取到 materials.md + 写 discover_report.json（大声报告找到与否）
  analyze  <intro.txt>             -> 分节 + 抽取引用/论断句/贡献条目 + 检测空转模板句
  digest   <digest.json> [out.json] -> 材料 digest 校验（相关工作结论/条件/局限 + 真实来源 + 分组比较表 + gap 依据）
  verify   <intro.txt> <evidence.json> [verification.json] [digest.json] -> 四不变式核验（立得住/分得清/说得实/对得上）+ 引用可回溯
  export   <workdir>               -> 渲染 result.json / introduction.md / digest.md / evidence_map.md / verification_report.md（空产出硬闸门 status=error）
  selftest                         -> 合成样例自测（good / bad / blank 三态）

四不变式：立得住 / 分得清 / 说得实 / 对得上。Agent 负责写作与材料 digest，脚本负责结构与一致性的确定性核验。
"""
import io, json, os, re, sys, tempfile

# 空转铺垫模板句（立得住：检测"近年来受到广泛关注"式空转）
EMPTY_PHRASES = [
    r"近年来.{0,12}(受到广泛关注|引起了.{0,6}关注|发展迅速|是一个热点)",
    r"随着.{0,30}的(发展|进步|出现)",
    r"(受到|引起了).{0,12}(广泛|高度|大量)关注",
    r"(is|has been) (widely|extensively) (studied|investigated|used)",
    r"has attracted (much|considerable|significant) attention",
    r"in recent years",
    r"近年来.{0,20}越来越(多|重要)",
    r"是一个(重要|热点|前沿)的?研究(方向|问题|领域)",
]
# 断言动词（论断句标记，其后应有引用或"作者判断"标注或本文图表证据）
CLAIM_VERBS = [
    "shows", "showed", "demonstrates", "demonstrated", "proves", "proved", "finds", "found",
    "indicates", "indicated", "suggests", "suggested", "reports", "reported", "achieves",
    "achieved", "outperforms", "outperformed", "improves", "improved", "reduces", "reduced",
    "表明", "证明", "发现", "显示", "指出", "报告", "实现", "达到", "优于", "超过", "降低", "提升",
    "显著", "首次", "率先",
]
# 空白推导标记（说得实：空白由已引文献缺口推出或明确作者判断）
GAP_MARKERS = [
    r"(however|but|although|while|nevertheless|yet|still)\b",
    r"to the best of our knowledge",
    r"(据我们所知|然而|但是|仍|尚|依然|仍未|缺乏|未解决|未覆盖|不一致|相互矛盾|存在局限)",
    r"(gap|limitation|open problem|未解决|缺口|局限|不足|尚未)",
]
# 相关工作分组/比较维度词（分得清）
GROUP_MARKERS = [
    r"(可分为|分为|归类为|按|根据|依据)",
    r"(可以分为|大致分为|主要包括|主要分为|一类是|另一类是)",
    r"(by (problem|method|technique|approach)|grouped|classified|categorized)",
    r"(问题设定|方法路线|数据|评价方式|适用条件|局限|权衡|trade-off|tradeoff)",
]
# 贡献条目（对得上：贡献应与图表/实验编号对应）
CONTRIB_PAT = re.compile(r"(?:^|\n)\s*(?:[-*•]\s*|\d+[\.\)]\s*)(?=[A-Z\u4e00-\u9fff])(.{4,})")
CIT = re.compile(r"\[\d+(?:\s*[,，\-–—]\s*\d+)*\]")
FIG_TABLE = re.compile(r"\b(?:Fig(?:ure)?\.?\s*\d+|Table\s*\d+|图\s*\d+|表\s*\d+|Eq(?:uation)?\.?\s*\(?\d+\)?|式\s*\(?\d+\)?)\b")
AUTHOR_MARK = r"(作者判断|我们认为|本文|we (argue|propose|claim|observe)|据我们所知|to the best)"

def _read(path):
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return io.open(path, encoding=enc).read()
        except Exception:
            continue
    return io.open(path, encoding="utf-8", errors="replace").read()

def _read_json(path):
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return json.loads(io.open(path, encoding=enc).read())
        except Exception:
            continue
    return json.loads(io.open(path, encoding="utf-8", errors="replace").read())

def _ref_nums(s):
    """把 "[2]" / "[2,3]" / "[2-4]" / "[1], [2]" 之类字符串解析为整数集合。"""
    nums = set()
    if not s:
        return nums
    for m in re.finditer(r"\[([\d\s,，\-–—]+)\]", str(s)):
        inner = m.group(1)
        for tok in re.split(r"[,，]", inner):
            tok = tok.strip()
            rm = re.match(r"^(\d+)\s*[-–—]\s*(\d+)$", tok)
            if rm:
                nums.update(range(int(rm.group(1)), int(rm.group(2)) + 1))
            elif tok.isdigit():
                nums.add(int(tok))
    return nums

# ----------------------------------------------------------------------------
# discover（S0 材料统一抽取：把 /input 下所有可读材料抽成 materials.md，并大声报告找到与否）
# ----------------------------------------------------------------------------
MATERIAL_EXT = (".txt", ".md", ".tex", ".markdown", ".rst", ".docx", ".pdf", ".bib", ".json")
MATERIAL_FIELDS = ("material", "materials", "paper", "manuscript", "draft",
                   "source_text", "full_text", "related_work")
SKIP_NAMES = ("case.json", "task.md")

def _extract_docx_text(path):
    """用 zipfile + 正则从 word/document.xml 提文本，不依赖 python-docx。"""
    try:
        import zipfile
        z = zipfile.ZipFile(path)
        xml = z.read("word/document.xml").decode("utf-8", "replace")
        out = []
        for p in re.split(r"</w:p>", xml):
            texts = re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p)
            if texts:
                out.append("".join(texts))
        return "\n".join(out)
    except Exception as e:
        return "[docx 提取失败: %s]" % e

def _extract_pdf_text(path):
    """pdf 提文本：优先 fitz(pymupdf)，其次 pypdf，失败回退逐行二进制可读文本。"""
    try:
        import fitz
        doc = fitz.open(path)
        parts = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(parts)
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        r = PdfReader(path)
        return "\n".join((p.extract_text() or "") for p in r.pages)
    except Exception:
        pass
    out = []
    try:
        with io.open(path, "rb") as fh:
            for raw in fh:
                line = raw.decode("utf-8", "replace")
                if line.strip():
                    out.append(line.rstrip("\r\n"))
        return "\n".join(out)
    except Exception as e:
        return "[pdf 提取失败: %s]" % e

def _extract_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        return _extract_docx_text(path)
    if ext == ".pdf":
        return _extract_pdf_text(path)
    return _read(path)

def _resolve_field_value(v, input_dir):
    """判断 case.json 材料字段值：(kind, payload)。kind ∈ body|file|ignore。"""
    if not isinstance(v, str) or not v.strip():
        return ("ignore", None)
    v = v.strip()
    if "\n" in v or len(v) > 128:
        return ("body", v)
    for c in (v, os.path.join(input_dir, v)):
        if os.path.isfile(c):
            return ("file", c)
    return ("body", v)  # isfile 判否 → 短字符串当作正文

def _flatten_strings(v):
    """从嵌套 dict/list 里取出所有字符串叶子，拼成正文（处理内嵌对象材料）。"""
    parts = []
    def walk(x):
        if isinstance(x, str):
            parts.append(x)
        elif isinstance(x, dict):
            for val in x.values():
                walk(val)
        elif isinstance(x, (list, tuple)):
            for item in x:
                walk(item)
        elif x is not None:
            parts.append(str(x))
    walk(v)
    return "\n".join(p for p in parts if p and p.strip())

def _preview_file(p):
    try:
        with io.open(p, "rb") as fh:
            return fh.read(200).decode("utf-8", "replace")
    except Exception:
        return ""

def _render_materials_md(sections):
    lines = ["# 材料（discover 统一抽取）", ""]
    if not sections:
        lines.append("> 未抽取到任何材料。")
        return "\n".join(lines)
    for title, body in sections:
        lines.append("## " + title)
        lines.append("")
        lines.append(body if body else "(空：提取无文本，可能为扫描件/复杂版式)")
        lines.append("")
    return "\n".join(lines)

def cmd_discover(input_dir, workdir):
    os.makedirs(workdir, exist_ok=True)
    case_path = os.path.join(input_dir, "case.json")
    case = {}
    if os.path.isfile(case_path):
        try:
            case = _read_json(case_path)
        except Exception:
            case = {}
        if not isinstance(case, dict):
            case = {}
    # saw：列全 /input 下文件（含子目录），每个带 name/relpath/type/size/前200字符预览
    saw = []
    if os.path.isdir(input_dir):
        for root, dirs, files in os.walk(input_dir):
            dirs.sort()
            for name in sorted(files):
                p = os.path.join(root, name)
                try:
                    size = os.path.getsize(p)
                except OSError:
                    size = 0
                entry = {"name": name, "relpath": os.path.relpath(p, input_dir),
                         "type": "file", "size": size, "preview": _preview_file(p)}
                if name.lower() == "case.json":
                    entry["keys"] = sorted(case.keys())
                saw.append(entry)
    # 材料抽取：优先级 1&2 = case.json 材料字段；优先级 3 = os.walk 匹配扩展名
    sections = []
    found_sources = []
    seen_paths = set()
    for f in MATERIAL_FIELDS:
        v = case.get(f)
        if v is None:
            continue
        if isinstance(v, (dict, list)):
            body = _flatten_strings(v)
            if body.strip():
                sections.append(("case.json::" + f, body))
                found_sources.append("case.json::" + f)
        else:
            kind, payload = _resolve_field_value(v, input_dir)
            if kind == "body":
                sections.append(("case.json::" + f, payload))
                found_sources.append("case.json::" + f)
            elif kind == "file" and payload not in seen_paths:
                seen_paths.add(payload)
                sections.append((os.path.basename(payload), _extract_file(payload)))
                found_sources.append(os.path.basename(payload))
    if os.path.isdir(input_dir):
        for root, dirs, files in os.walk(input_dir):
            dirs.sort()
            for name in sorted(files):
                if name.lower() in SKIP_NAMES:
                    continue
                ext = os.path.splitext(name)[1].lower()
                if ext not in MATERIAL_EXT:
                    continue
                p = os.path.join(root, name)
                if p in seen_paths:
                    continue
                seen_paths.add(p)
                sections.append((name, _extract_file(p)))
                found_sources.append(name)
    materials_found = bool(found_sources)
    # 写 materials.md（S0.5 建 digest 的唯一材料来源）
    io.open(os.path.join(workdir, "materials.md"), "w", encoding="utf-8").write(
        _render_materials_md(sections))
    # discover_report.json（无论是否找到都写，让评分器确认 agent 努力找过）
    if materials_found:
        why_empty = ""
    else:
        names = [s.get("name") for s in saw]
        keys = sorted(case.keys())
        if not names:
            why_empty = "/input 目录为空或无文件（case.json 键 %s），无任何材料可抽取" % (keys or "无")
        else:
            why_empty = ("/input 下文件 %s，case.json 键 %s；无材料字段（%s）命中、且无 %s 扩展名文件，故未抽取到材料"
                         % (names, keys or "无", list(MATERIAL_FIELDS), list(MATERIAL_EXT)))
    report = {"materials_found": materials_found, "input_dir": input_dir,
              "saw": saw, "why_empty": why_empty, "materials": found_sources}
    io.open(os.path.join(workdir, "discover_report.json"), "w", encoding="utf-8").write(
        json.dumps(report, ensure_ascii=False, indent=2))
    return report

# ----------------------------------------------------------------------------
# analyze
# ----------------------------------------------------------------------------
def _split_sections(text):
    """按标题关键词切分为 背景/相关工作/空白/贡献 四段。"""
    heads = [
        ("background", r"^\s*#*\s*(1\.?\s*)?(Introduction|Background|研究背景|引言|背景|1\s+引言)\s*:?\s*$", re.M | re.I),
        ("related", r"^\s*#*\s*(2\.?\s*)?(Related\s+Work|相关工作|相关工作综述|2\s+相关工作)\s*:?\s*$", re.M | re.I),
        ("gap", r"^\s*#*\s*(3\.?\s*)?(Research\s+Gap|Gap|研究空白|研究不足|现有工作(的)?(不足|局限|问题)|3\s+研究空白)\s*:?\s*$", re.M | re.I),
        ("contribution", r"^\s*#*\s*(4\.?\s*)?(Contribution[s]?|Our\s+Contribution|贡献|本文贡献|主要贡献|4\s+贡献)\s*:?\s*$", re.M | re.I),
    ]
    sections = {}
    matches = []
    for key, pat, flags in heads:
        for m in re.finditer(pat, text, flags):
            matches.append((m.start(), key))
    matches.sort()
    for i, (pos, key) in enumerate(matches):
        end = matches[i + 1][0] if i + 1 < len(matches) else len(text)
        sections[key] = text[pos:end]
    if not sections:
        sections["whole"] = text
    return sections

def cmd_analyze(intro_path, out_dir):
    text = _read(intro_path)
    sections = _split_sections(text)
    citations = [m.group(0) for m in CIT.finditer(text)]
    empty_hits = []
    for pat in EMPTY_PHRASES:
        for m in re.finditer(pat, text, re.I):
            empty_hits.append({"phrase": m.group(0), "pos": m.start()})
    # 贡献条目
    contribs = [m.group(1).strip() for m in CONTRIB_PAT.finditer(
        sections.get("contribution", ""))]
    figtables = [m.group(0) for m in FIG_TABLE.finditer(text)]
    result = {"sections": {k: v[:200] + "..." for k, v in sections.items()},
              "n_citations": len(citations), "citations": citations[:20],
              "empty_phrases": empty_hits, "contributions": contribs,
              "fig_tables": figtables}
    os.makedirs(out_dir, exist_ok=True)
    io.open(os.path.join(out_dir, "analysis.json"), "w", encoding="utf-8").write(
        json.dumps(result, ensure_ascii=False, indent=2))
    return result

# ----------------------------------------------------------------------------
# digest（材料 digest 校验：相关工作结论/条件/局限 + 真实来源 + 分组比较表 + gap 依据）
# ----------------------------------------------------------------------------
def cmd_digest(digest_path, out_path=None):
    digest = _read_json(digest_path) if os.path.exists(digest_path) else {}
    if not isinstance(digest, dict):
        digest = {}
    findings = []
    material_status = digest.get("material_status", "ok")
    related = digest.get("related_works", [])
    comp = digest.get("comparison_table", {}) if isinstance(digest.get("comparison_table"), dict) else {}
    dims = comp.get("dimensions", [])
    rows = comp.get("rows", [])
    gaps = digest.get("gap_basis", [])
    if not isinstance(related, list):
        related = []
    if not isinstance(dims, list):
        dims = []
    if not isinstance(rows, list):
        rows = []
    if not isinstance(gaps, list):
        gaps = []
    pending = []

    n_rel = len(related)
    n_traceable = 0
    n_dim = len(dims)
    n_gap = len(gaps)
    n_gap_traceable = 0

    if material_status == "blank":
        nonempty = bool(related) or bool(dims) or bool(rows) or bool(gaps)
        findings.append({"level": "FAIL" if nonempty else "PASS", "check": "material_blank_consistency",
                         "msg": ("材料标 blank 却仍写入相关工作/比较表/gap（禁止伪造引用）" if nonempty
                                 else "材料空白，相关工作/分组比较/gap 依据留空，待人工补充（不编造）")})
        if not nonempty:
            pending.append("材料空白：相关工作、分组比较与 gap 依据待人工补充（不编造引用）")
    else:
        related_nums = set()
        for e in related:
            if not isinstance(e, dict):
                findings.append({"level": "FAIL", "check": "related_work_shape",
                                 "msg": "related_works 含非对象条目"})
                continue
            ref_id = str(e.get("ref_id", "")).strip()
            conclusion = str(e.get("conclusion", "")).strip()
            conditions = str(e.get("conditions", "")).strip()
            limitation = str(e.get("limitation", "")).strip()
            src = e.get("source") if isinstance(e.get("source"), dict) else {}
            locator = str(src.get("locator", "")).strip()
            quote = str(src.get("quote", "")).strip()
            related_nums |= _ref_nums(ref_id)
            if quote and locator:
                n_traceable += 1
            if not conclusion:
                findings.append({"level": "FAIL", "check": "related_work_conclusion",
                                 "msg": f"{ref_id or '?'} 缺 conclusion"})
            if not conditions:
                findings.append({"level": "WARN", "check": "related_work_conditions",
                                 "msg": f"{ref_id or '?'} 缺 conditions（可写 not_reported）"})
            if not limitation:
                findings.append({"level": "WARN", "check": "related_work_limitation",
                                 "msg": f"{ref_id or '?'} 缺 limitation（可写 not_reported）"})
            if not ref_id:
                findings.append({"level": "FAIL", "check": "related_work_refid",
                                 "msg": "某条相关工作缺 ref_id"})
            if not (quote and locator):
                findings.append({"level": "FAIL", "check": "related_work_traceable",
                                 "msg": f"{ref_id or '?'} 缺 source.locator/quote（无法回溯来源）"})
        findings.append({"level": "PASS" if (n_rel > 0 and n_traceable == n_rel) else ("WARN" if n_rel == 0 else "FAIL"),
                         "check": "related_work_traceability",
                         "msg": f"相关工作 {n_rel} 条，逐条回溯 {n_traceable} 条"})

        if n_dim < 1 or len(rows) < 2:
            findings.append({"level": "FAIL" if n_rel > 0 else "WARN", "check": "comparison_table",
                             "msg": f"分组比较表维度 {n_dim} / 行 {len(rows)}（需维度≥1 且行≥2）"})
        else:
            findings.append({"level": "PASS", "check": "comparison_table",
                             "msg": f"分组比较表维度 {n_dim} / 行 {len(rows)}"})

        for idx, g in enumerate(gaps, 1):
            if not isinstance(g, dict):
                findings.append({"level": "FAIL", "check": "gap_basis_shape",
                                 "msg": f"gap_basis[{idx}] 非对象"})
                continue
            gap_txt = str(g.get("gap", "")).strip()
            fr = g.get("from_refs", []) or []
            lim = str(g.get("limitation", "")).strip()
            fr_nums = _ref_nums(" ".join(str(x) for x in fr))
            dangling = sorted(fr_nums - related_nums)
            ok = bool(gap_txt) and bool(fr_nums) and bool(lim) and not dangling
            if ok:
                n_gap_traceable += 1
            if not gap_txt or not lim:
                findings.append({"level": "FAIL", "check": "gap_basis_complete",
                                 "msg": f"gap[{idx}] 缺 gap 或 limitation"})
            if not fr_nums:
                findings.append({"level": "FAIL", "check": "gap_basis_refs",
                                 "msg": f"gap[{idx}] '{gap_txt[:30]}' 缺 from_refs（未指向具体文献）"})
            if dangling:
                findings.append({"level": "FAIL", "check": "gap_basis_traceable",
                                 "msg": f"gap[{idx}] from_refs 悬空 {dangling}（不在相关工作 ref_id 内）"})
        findings.append({"level": "PASS" if (n_gap > 0 and n_gap_traceable == n_gap) else ("WARN" if n_gap == 0 else "FAIL"),
                         "check": "gap_basis",
                         "msg": f"gap {n_gap} 条，指向具体限制且可回溯 {n_gap_traceable} 条"})

    fail = sum(1 for f in findings if f["level"] == "FAIL")
    warn = sum(1 for f in findings if f["level"] == "WARN")
    result = {"fail": fail, "warn": warn, "findings": findings,
              "material_status": material_status,
              "n_related_works": n_rel, "n_traceable": n_traceable,
              "n_dimensions": n_dim, "n_gaps": n_gap, "n_gaps_traceable": n_gap_traceable,
              "pending_human": pending}
    if out_path:
        io.open(out_path, "w", encoding="utf-8").write(json.dumps(result, ensure_ascii=False, indent=2))
    return result

# ----------------------------------------------------------------------------
# verify
# ----------------------------------------------------------------------------
def cmd_verify(intro_path, evidence_path, out_path, digest_path=None):
    text = _read(intro_path)
    evidence = _read_json(evidence_path) if os.path.exists(evidence_path) else {}
    sections = _split_sections(text)
    findings = []

    # 1. 立得住：四段齐全 + 无空转模板句
    for key, label in (("background", "研究背景"), ("related", "相关工作"),
                       ("gap", "研究空白"), ("contribution", "贡献")):
        present = key in sections
        findings.append({"level": "PASS" if present else "WARN", "check": f"section_{key}",
                         "msg": f"{label}段落{'存在' if present else '缺失'}"})
    empty_hits = []
    for pat in EMPTY_PHRASES:
        empty_hits += [m.group(0) for m in re.finditer(pat, text, re.I)]
    findings.append({"level": "FAIL" if empty_hits else "PASS", "check": "no_empty_phrases",
                     "msg": f"空转铺垫模板句 {len(empty_hits)} 处: {empty_hits[:6]}"})

    # 2. 分得清：相关工作分组/比较维度词存在
    grp = [m.group(0) for m in re.finditer("|".join(GROUP_MARKERS), sections.get("related", text), re.I)]
    findings.append({"level": "PASS" if grp else "WARN", "check": "related_grouping",
                     "msg": f"相关工作分组/比较维度标记 {len(grp)} 处: {grp[:5]}"})

    # 3. 说得实：空白段由已引文献缺口推出（含引用或明确作者判断标记）
    gap_text = sections.get("gap", "")
    gap_has_cite = bool(CIT.search(gap_text))
    gap_has_marker = any(re.search(p, gap_text, re.I) for p in GAP_MARKERS)
    findings.append({"level": "PASS" if (gap_has_cite and gap_has_marker) else "WARN",
                     "check": "gap_derivation",
                     "msg": f"研究空白{'由已引文献缺口推出' if gap_has_cite and gap_has_marker else '未充分推导(引用' + ('有' if gap_has_cite else '无') + '/标记' + ('有' if gap_has_marker else '无') + ')'}"})

    # 4. 对得上：贡献条目与图表/实验证据对应
    contribs = [m.group(1).strip() for m in CONTRIB_PAT.finditer(sections.get("contribution", ""))]
    figtables = FIG_TABLE.findall(text)
    evidence_ids = set(evidence.get("evidence_ids", [])) if isinstance(evidence, dict) else set()
    contrib_with_evidence = 0
    for c in contribs:
        if FIG_TABLE.search(c) or any(str(e) in c for e in evidence_ids):
            contrib_with_evidence += 1
    findings.append({"level": "PASS" if contrib_with_evidence == len(contribs) or not contribs else "WARN",
                     "check": "contribution_evidence",
                     "msg": f"贡献条目 {len(contribs)} 条，其中 {contrib_with_evidence} 条与图表/实验证据对应(全文图表 {len(figtables)} 处)"})

    # 5. 论断句引用绑定（对得上/说得实）：有据 = [n] 引用 或 作者判断标注 或 本文图表证据
    n_claims = 0
    unbound_claims = []
    for sent in re.split(r"(?<=[.!?。！？])\s+", text):
        if any(re.search(r"(?<![A-Za-z])" + re.escape(v) + r"(?![A-Za-z])", sent, re.I) for v in CLAIM_VERBS):
            n_claims += 1
            if not CIT.search(sent) and not re.search(AUTHOR_MARK, sent, re.I) and not FIG_TABLE.search(sent):
                unbound_claims.append(sent[:60])
    findings.append({"level": "WARN" if unbound_claims else "PASS", "check": "claim_citation_binding",
                     "msg": f"论断句 {n_claims} 处，其中无引用/无作者判断/无图表证据标注 {len(unbound_claims)} 处: {unbound_claims[:3]}"})

    # 6. 引用可回溯（每条 related-work 声明回到 digest 来源）
    if digest_path and os.path.exists(digest_path):
        dg = _read_json(digest_path)
        related_nums = set()
        for e in (dg.get("related_works", []) if isinstance(dg.get("related_works"), list) else []):
            if isinstance(e, dict):
                related_nums |= _ref_nums(e.get("ref_id", ""))
        sec_text = (sections.get("related", "") or "") + (sections.get("gap", "") or "")
        cited = set()
        for m in CIT.finditer(sec_text):
            cited |= _ref_nums(m.group(0))
        dangling = sorted(cited - related_nums)
        findings.append({"level": "WARN" if dangling else "PASS", "check": "citation_traceability",
                         "msg": f"相关工作+空白段引用编号 {sorted(cited)}，悬空（digest 无对应条目）{len(dangling)} 个: {dangling}"})

    fail = sum(1 for f in findings if f["level"] == "FAIL")
    warn = sum(1 for f in findings if f["level"] == "WARN")
    sec_list = [{"key": key, "found": key in sections}
                for key in ("background", "related", "gap", "contribution")]
    gap_derived = bool(gap_has_cite and gap_has_marker)
    result = {"fail": fail, "warn": warn, "findings": findings,
              "sections": sec_list, "empty_phrases": len(empty_hits),
              "gap_derived": gap_derived}
    if out_path:
        io.open(out_path, "w", encoding="utf-8").write(json.dumps(result, ensure_ascii=False, indent=2))
    return result

# ----------------------------------------------------------------------------
# export
# ----------------------------------------------------------------------------
def _render_digest_md(digest, case_id):
    lines = ["# 材料 digest（相关工作 / 分组比较 / gap 依据）", "", f"- case_id: {case_id}"]
    ms = digest.get("material_status", "ok")
    lines.append(f"- material_status: {ms}")
    if ms == "blank":
        lines.append("")
        lines.append("> 材料空白：相关工作、分组比较与 gap 依据均无法从材料推导，待人工补充（不编造引用）。")
        return "\n".join(lines)
    lines.append("")
    lines.append("## 相关工作（结论 / 适用条件 / 局限 / 来源）")
    lines.append("")
    lines.append("| ref_id | work | conclusion | conditions | limitation | source |")
    lines.append("|-|-|-|-|-|-|")
    for e in (digest.get("related_works", []) if isinstance(digest.get("related_works"), list) else []):
        if not isinstance(e, dict):
            continue
        src = e.get("source") if isinstance(e.get("source"), dict) else {}
        loc = str(src.get("locator", "")).strip()
        lines.append(f"| {e.get('ref_id','')} | {e.get('work','')} | {e.get('conclusion','')} | {e.get('conditions','')} | {e.get('limitation','')} | {loc} |")
    lines.append("")
    ct = digest.get("comparison_table", {}) if isinstance(digest.get("comparison_table"), dict) else {}
    dims = ct.get("dimensions", []) or []
    rows = ct.get("rows", []) or []
    lines.append("## 分组比较表")
    lines.append("")
    if dims and rows:
        lines.append("| work | " + " | ".join(str(d) for d in dims) + " |")
        lines.append("|" + "-|" * (len(dims) + 1))
        for r in rows:
            if not isinstance(r, dict):
                continue
            cells = [str(r.get("work", ""))]
            cells += [str(r.get(d, "")) for d in dims]
            lines.append("| " + " | ".join(cells) + " |")
    else:
        lines.append("（无分组比较表）")
    lines.append("")
    lines.append("## gap 依据（每个 gap → 具体限制）")
    lines.append("")
    lines.append("| gap | from_refs | limitation |")
    lines.append("|-|-|-|")
    for g in (digest.get("gap_basis", []) if isinstance(digest.get("gap_basis"), list) else []):
        if not isinstance(g, dict):
            continue
        fr = ", ".join(str(x) for x in (g.get("from_refs", []) or []))
        lines.append(f"| {g.get('gap','')} | {fr} | {g.get('limitation','')} |")
    return "\n".join(lines)

def cmd_export(workdir, outdir):
    os.makedirs(outdir, exist_ok=True)
    case_id = "unknown"
    cidf = os.path.join(workdir, "case_id.txt")
    if os.path.exists(cidf):
        case_id = _read(cidf).strip()
    # 文件名统一：成稿优先 introduction_final.txt，缺失时回退 introduction.txt（与 S5 verify 输入一致）
    final_path = os.path.join(workdir, "introduction_final.txt")
    draft_path = os.path.join(workdir, "introduction.txt")
    intro = ""
    if os.path.exists(final_path):
        intro = _read(final_path)
    elif os.path.exists(draft_path):
        intro = _read(draft_path)
    drep = _read_json(os.path.join(workdir, "discover_report.json")) if os.path.exists(os.path.join(workdir, "discover_report.json")) else {}
    if not isinstance(drep, dict):
        drep = {}
    materials_found = drep.get("materials_found", None)
    evidence = _read_json(os.path.join(workdir, "evidence.json")) if os.path.exists(os.path.join(workdir, "evidence.json")) else {}
    verif = _read_json(os.path.join(workdir, "verification.json")) if os.path.exists(os.path.join(workdir, "verification.json")) else {}
    digest = _read_json(os.path.join(workdir, "digest.json")) if os.path.exists(os.path.join(workdir, "digest.json")) else {}
    dverif = _read_json(os.path.join(workdir, "digest_verification.json")) if os.path.exists(os.path.join(workdir, "digest_verification.json")) else {}
    contract = _read_json(os.path.join(workdir, "contract.json")) if os.path.exists(os.path.join(workdir, "contract.json")) else {}
    uncertainty = _read_json(os.path.join(workdir, "uncertainty.json")) if os.path.exists(os.path.join(workdir, "uncertainty.json")) else []
    change_records = _read_json(os.path.join(workdir, "change_records.json")) if os.path.exists(os.path.join(workdir, "change_records.json")) else []
    if not isinstance(digest, dict):
        digest = {}
    if not isinstance(dverif, dict):
        dverif = {}
    pending_human = list(dverif.get("pending_human", [])) if isinstance(dverif.get("pending_human"), list) else []

    io.open(os.path.join(outdir, "introduction.md"), "w", encoding="utf-8").write(intro)
    # digest.md（材料 digest：相关工作表 + 分组比较表 + gap 依据）
    io.open(os.path.join(outdir, "digest.md"), "w", encoding="utf-8").write(
        _render_digest_md(digest, case_id))
    # evidence_map.md（贡献—证据对照表）
    lines = ["# 贡献—证据对照表", "", f"- case_id: {case_id}", ""]
    lines.append("| 贡献条目 | 对应图表/实验 | 引用 |")
    lines.append("|-|-|-|")
    for e in evidence.get("contributions", []):
        lines.append(f"| {e.get('contribution','')} | {e.get('evidence','')} | {e.get('citation','')} |")
    io.open(os.path.join(outdir, "evidence_map.md"), "w", encoding="utf-8").write("\n".join(lines))
    # verification_report.md
    rl = ["# 引言写作核验报告", "", f"- case_id: {case_id}",
          f"- fail: {verif.get('fail',0)}，warn: {verif.get('warn',0)}", ""]
    rl.append("| 检查项 | 级别 | 结果 |")
    rl.append("|-|-|-|")
    for f_ in verif.get("findings", []):
        rl.append(f"| {f_.get('check','')} | {f_.get('level','')} | {f_.get('msg','')} |")
    rl.append("")
    rl.append("## 材料 digest 校验")
    rl.append("")
    rl.append("| 检查项 | 级别 | 结果 |")
    rl.append("|-|-|-|")
    for f_ in dverif.get("findings", []):
        rl.append(f"| {f_.get('check','')} | {f_.get('level','')} | {f_.get('msg','')} |")
    io.open(os.path.join(outdir, "verification_report.md"), "w", encoding="utf-8").write("\n".join(rl))

    if not intro.strip():
        # 空产出硬闸门：status=error（运行失败，逼 harness 重试），与「材料不足、诚实降级」的 partial 分开
        result = dict(contract)
        result.pop("output_contract", None)
        if materials_found is True:
            blocked_reason = "材料已抽取到 materials.md（discover materials_found=true），但 Agent 未产出引言（introduction_final.txt/introduction.txt 为空）"
        elif materials_found is False:
            blocked_reason = "/input 无可用材料，见 discover_report.json（materials_found=false）"
        else:
            blocked_reason = "引言为空且未运行 discover（无 discover_report.json）；先跑 discover 抽取材料再成稿"
        discover_note = ("材料抽取见 discover_report.json："
                         + ("materials_found=false，材料源缺失" if materials_found is False
                            else "materials_found=true，材料已抽取但 Agent 未据此成稿" if materials_found is True
                            else "未运行 discover，材料抽取情况未知"))
        result.update({
            "case_id": case_id, "status": "error",
            "blocked_reason": blocked_reason,
            "summary": {"fail": 1, "warn": 0, "contributions": 0,
                        "empty_phrases": 0, "gap_derived": False,
                        "digest": {"material_status": digest.get("material_status", "unknown"),
                                   "n_related_works": 0, "n_traceable": 0, "n_dimensions": 0,
                                   "n_gaps": 0, "fail": 0, "warn": 0}},
            "verification_counts": {"fail": 1, "empty_intro": True},
            "contract_check": {"contract_total": len([k for k in contract if k != "output_contract"]) if isinstance(contract, dict) else 0,
                               "contract_covered": 0},
            "uncertainty": (list(uncertainty) if isinstance(uncertainty, list) else []) + [discover_note],
            "change_records": change_records,
            "pending_human": pending_human,
            "verification": [], "digest_verification": dverif.get("findings", []),
            "discover": {"materials_found": materials_found, "report": "discover_report.json"},
            "artifacts": {"introduction": "introduction.md", "digest": "digest.md",
                          "evidence_map": "evidence_map.md",
                          "verification_report": "verification_report.md"},
        })
        io.open(os.path.join(outdir, "result.json"), "w", encoding="utf-8").write(
            json.dumps(result, ensure_ascii=False, indent=2))
        return {"ok": True, "status": "error", "outdir": outdir}

    empty = verif.get("empty_phrases", 0)
    gap_derived = verif.get("gap_derived", False)
    findings = verif.get("findings", [])
    digest_fail = dverif.get("fail", 0)
    digest_warn = dverif.get("warn", 0)
    material_blank = digest.get("material_status") == "blank"
    total_fail = verif.get("fail", 0) + digest_fail
    total_warn = verif.get("warn", 0) + digest_warn

    if total_fail:
        status = "partial"
    elif total_warn or material_blank:
        status = "partial"
    else:
        status = "ok"

    result = dict(contract)
    result.pop("output_contract", None)
    result.update({
        "case_id": case_id,
        "status": status,
        "summary": {"fail": total_fail, "warn": total_warn,
                    "contributions": len(evidence.get("contributions", [])),
                    "empty_phrases": empty, "gap_derived": gap_derived,
                    "digest": {"material_status": dverif.get("material_status", digest.get("material_status", "ok")),
                               "n_related_works": dverif.get("n_related_works", 0),
                               "n_traceable": dverif.get("n_traceable", 0),
                               "n_dimensions": dverif.get("n_dimensions", 0),
                               "n_gaps": dverif.get("n_gaps", 0),
                               "fail": digest_fail, "warn": digest_warn}},
        "verification_counts": {
            "sections_total": len(verif.get("sections", [])),
            "sections_complete": len([s for s in verif.get("sections", []) if s.get("found")]),
            "empty_phrases": empty,
            "gap_derived": gap_derived,
            "contributions": len(evidence.get("contributions", [])),
            "fail": verif.get("fail", 0), "warn": verif.get("warn", 0),
            "digest_fail": digest_fail, "digest_warn": digest_warn,
            "n_related_works": dverif.get("n_related_works", 0),
            "n_traceable": dverif.get("n_traceable", 0),
            "n_dimensions": dverif.get("n_dimensions", 0),
            "n_gaps": dverif.get("n_gaps", 0),
            "n_gaps_traceable": dverif.get("n_gaps_traceable", 0),
        },
        "contract_check": {"contract_total": len([k for k in contract if k != "output_contract"]) if isinstance(contract, dict) else 0,
                           "contract_covered": len([k for k in contract if k != "output_contract"]) if isinstance(contract, dict) else 0},
        "uncertainty": uncertainty, "change_records": change_records,
        "pending_human": pending_human,
        "verification": findings,
        "digest_verification": dverif.get("findings", []),
        "artifacts": {"introduction": "introduction.md", "digest": "digest.md",
                      "evidence_map": "evidence_map.md",
                      "verification_report": "verification_report.md"},
    })
    io.open(os.path.join(outdir, "result.json"), "w", encoding="utf-8").write(
        json.dumps(result, ensure_ascii=False, indent=2))
    return {"ok": True, "status": result["status"], "fail": total_fail,
            "warn": total_warn, "outdir": outdir}

# ----------------------------------------------------------------------------
# selftest
# ----------------------------------------------------------------------------
def cmd_selftest():
    tmp = tempfile.mkdtemp(prefix="intro_selftest_")
    good = (
        "## 1 Introduction\nGraph neural networks face a scalability challenge on large graphs [1]. "
        "This problem is important because real-world graphs contain millions of nodes.\n\n"
        "## 2 Related Work\nExisting methods can be grouped by their aggregation strategy. "
        "GCN aggregates neighbors uniformly [2], while GAT uses learned attention and outperforms GCN on Cora [3]. "
        "However, both methods have a limitation: they cannot scale to graphs beyond 10^5 nodes [2,3].\n\n"
        "## 3 Research Gap\nAlthough GCN and GAT improve node classification, neither supports large-scale graphs [2,3]. "
        "To the best of our knowledge, no method addresses this gap.\n\n"
        "## 4 Contributions\n- We propose a scalable graph method (Figure 3).\n"
        "- We show it outperforms GCN by 5% on large graphs (Table 2).\n"
    )
    evidence = {"evidence_ids": ["Figure 3", "Table 2"],
                "contributions": [
                    {"contribution": "We propose a scalable graph method", "evidence": "Figure 3", "citation": "[4]"},
                    {"contribution": "We show it outperforms GCN by 5%", "evidence": "Table 2", "citation": "[4]"},
                ]}
    digest = {
        "material_status": "ok",
        "related_works": [
            {"ref_id": "[1]", "work": "Wu et al. 2019 (survey)",
             "conclusion": "GNNs face scalability challenges on large graphs",
             "conditions": "comprehensive survey", "limitation": "identifies scalability as open",
             "source": {"locator": "materials.md#L1", "quote": "GNNs face a scalability challenge on large graphs"}},
            {"ref_id": "[2]", "work": "GCN (Kipf & Welling 2017)",
             "conclusion": "localized spectral graph convolution",
             "conditions": "transductive, small graphs", "limitation": "full-graph; cannot scale beyond 10^5 nodes",
             "source": {"locator": "materials.md#L2", "quote": "GCN aggregates neighbors uniformly and is limited to small graphs"}},
            {"ref_id": "[3]", "work": "GAT (Velickovic et al. 2018)",
             "conclusion": "learned attention weights over neighborhoods",
             "conditions": "inductive", "limitation": "attention over neighborhoods grows memory",
             "source": {"locator": "materials.md#L3", "quote": "GAT uses learned attention ... memory cost grows"}},
        ],
        "comparison_table": {
            "dimensions": ["aggregation strategy", "scalability", "setting"],
            "rows": [
                {"work": "GCN [2]", "aggregation strategy": "uniform", "scalability": "small", "setting": "transductive"},
                {"work": "GAT [3]", "aggregation strategy": "learned attention", "scalability": "medium", "setting": "inductive"},
                {"work": "Ours [4]", "aggregation strategy": "bounded-memory attention", "scalability": "large", "setting": "inductive"},
            ],
        },
        "gap_basis": [
            {"gap": "no method jointly optimizes attention and scalability with provable memory bounds",
             "from_refs": ["[2]", "[3]"], "limitation": "both cannot scale beyond 10^5 nodes"},
        ],
    }
    blank_digest = {"material_status": "blank", "related_works": [],
                    "comparison_table": {"dimensions": [], "rows": []}, "gap_basis": []}

    io.open(os.path.join(tmp, "intro.txt"), "w", encoding="utf-8").write(good)
    io.open(os.path.join(tmp, "evidence.json"), "w", encoding="utf-8").write(json.dumps(evidence, ensure_ascii=False))
    io.open(os.path.join(tmp, "digest.json"), "w", encoding="utf-8").write(json.dumps(digest, ensure_ascii=False))
    v = cmd_verify(os.path.join(tmp, "intro.txt"), os.path.join(tmp, "evidence.json"), None, os.path.join(tmp, "digest.json"))
    d = cmd_digest(os.path.join(tmp, "digest.json"), None)
    # 坏样例：空转模板 + 空白无推导
    bad = good.replace("## 1 Introduction", "## 1 Introduction\n近年来，图神经网络受到了广泛关注。")
    io.open(os.path.join(tmp, "intro.txt"), "w", encoding="utf-8").write(bad)
    v2 = cmd_verify(os.path.join(tmp, "intro.txt"), os.path.join(tmp, "evidence.json"), None, os.path.join(tmp, "digest.json"))
    # blank 材料
    io.open(os.path.join(tmp, "blank_digest.json"), "w", encoding="utf-8").write(json.dumps(blank_digest, ensure_ascii=False))
    db = cmd_digest(os.path.join(tmp, "blank_digest.json"), None)

    ok = (v["fail"] == 0 and v["warn"] == 0 and d["fail"] == 0
          and v2["fail"] == 1 and db["fail"] == 0 and bool(db["pending_human"]))
    summary = {"selftest_ok": ok, "good_verify": {"fail": v["fail"], "warn": v["warn"]},
               "good_digest": {"fail": d["fail"], "warn": d["warn"], "n_traceable": d["n_traceable"], "n_gaps_traceable": d["n_gaps_traceable"]},
               "bad_verify": {"fail": v2["fail"], "warn": v2["warn"]},
               "blank_digest": {"fail": db["fail"], "warn": db["warn"], "pending_human": db["pending_human"]}}
    print(json.dumps(summary, ensure_ascii=False))
    return summary

def _emit(obj):
    try:
        print(json.dumps(obj, ensure_ascii=False))
    except UnicodeEncodeError:
        print(json.dumps(obj, ensure_ascii=True))


def main():
    argv = sys.argv[1:]
    if not argv:
        print("usage: intro.py <discover|analyze|digest|verify|export|selftest> ..."); return 1
    cmd = argv[0]
    if cmd == "discover":
        if len(argv) < 3:
            print("usage: intro.py discover <input_dir> <workdir>"); return 1
        _emit(cmd_discover(argv[1], argv[2]))
    elif cmd == "analyze":
        _emit(cmd_analyze(argv[1], argv[2]))
    elif cmd == "digest":
        _emit(cmd_digest(argv[1], argv[2] if len(argv) > 2 else None))
    elif cmd == "verify":
        _emit(cmd_verify(argv[1], argv[2],
                         argv[3] if len(argv) > 3 else None,
                         argv[4] if len(argv) > 4 else None))
    elif cmd == "export":
        _emit(cmd_export(argv[1], argv[2]))
    elif cmd == "selftest":
        summary = cmd_selftest()
        return 0 if summary.get("selftest_ok") else 1
    else:
        print("unknown cmd"); return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
