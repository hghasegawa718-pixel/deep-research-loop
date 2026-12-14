"""Portable research-state checks and honest manuscript counts (stdlib only)."""
import sys as _sys
from pathlib import Path as _Path
_ROOT = _Path(__file__).resolve().parent
while _ROOT.name != "scripts" and _ROOT.parent != _ROOT:
    _ROOT = _ROOT.parent
_SKILL_ROOT = _ROOT.parent
for _p in [_ROOT] + [q for q in _ROOT.rglob("*") if q.is_dir()]:
    _s = str(_p)
    if _s not in _sys.path:
        _sys.path.insert(0, _s)
import _paths


import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

# Keep runtime question/action identifiers verbatim; padding is not identity.
ID_PATTERNS = {"sources": r"S\d{3,}", "claims": r"C\d{3,}", "questions": r"Q\d+", "actions": r"A\d+"}
PHASES = {"researching", "drafting", "review", "completed", "partial", "blocked"}
MAX_CITATION_RANGE_IDS = 100
REFERENCE_TITLES = r"(?:参考文献|参考资料|References|Bibliography|Sources|原始来源与定位)"
REFERENCE_SUFFIX = r"(?:[ \t]*[（(:：][^\r\n]*)?[。:：]?"

# One evidence-tier vocabulary, byte-identical with research_grounding_audit.py.
EVIDENCE_TIERS = {
    "full_text": {"opened", "fulltext_via_search"},
    "snippet":   {"snippet_verified", "snippet_only"},
    "metadata":  {"metadata_only"},
    "none":      {"inaccessible"},
}
FULL_CONTENT_ACCESS = EVIDENCE_TIERS["full_text"]
VALID_ACCESS = frozenset().union(*EVIDENCE_TIERS.values())
EVIDENCE_GRADES = ("A", "B", "C", "D")
GRADE_RANK = {"A": 0, "B": 1, "C": 2, "D": 3}   # lower is stronger
MAX_SNIPPET_QUOTE_CHARS = 500


def access_tier(access):
    """Map one access value to its evidence tier; "unknown" when unrecognized."""
    if not isinstance(access, str):
        return "unknown"
    for tier, values in EVIDENCE_TIERS.items():
        if access in values:
            return tier
    return "unknown"


def infer_evidence_grade(reviewed_tiers, support_tiers):
    """Weakest-link grade from reviewed edges (only edges that passed validation).

    D = no reviewed edge; C = reviewed edges exist but none supports/contradicts
    (context-only, i.e. metadata/background); A = every support/contradict edge is
    full_text; B = at least one snippet-level support/contradict edge (a snippet
    never upgrades to A, even when a full_text edge is also present).
    """
    if not reviewed_tiers:
        return "D"
    if not support_tiers:
        return "C"
    if all(tier == "full_text" for tier in support_tiers):
        return "A"
    if "snippet" in support_tiers:
        return "B"
    return "C"


def reviewed_edge_errors(label, sid, source, edge, relation, tier):
    """Per-tier requirements for a reviewed=true edge; empty list means acceptable."""
    if tier == "unknown":
        return [f"{label}/{sid}: reviewed evidence needs a recognized access value "
                f"(got {source.get('access')!r}; valid: {', '.join(sorted(VALID_ACCESS))})"]
    if tier == "none":
        return [f"{label}/{sid}: an inaccessible source cannot be reviewed; keep reviewed=false and record the access gap"]
    if source.get("content") != "valid":
        return [f"{label}/{sid}: reviewed evidence needs content=valid (got {source.get('content')!r}); "
                f"error/login/empty/irrelevant pages cannot carry a reviewed edge"]
    problems = []
    if not edge.get("note"):
        problems.append(f"{label}/{sid}: reviewed evidence needs a note stating what the source shows")
    if tier in {"full_text", "snippet"} and not edge.get("locator"):
        problems.append(f"{label}/{sid}: reviewed {tier} evidence needs a locator")
    if tier == "snippet":
        quote, about = edge.get("quote"), edge.get("about")
        if not isinstance(quote, str) or not quote.strip():
            problems.append(f"{label}/{sid}: snippet evidence needs quote and about")
        elif len(quote.strip()) > MAX_SNIPPET_QUOTE_CHARS:
            problems.append(f"{label}/{sid}: snippet evidence needs quote and about (quote must be the source's own "
                            f"summary text of at most {MAX_SNIPPET_QUOTE_CHARS} characters; got {len(quote.strip())})")
        if not isinstance(about, str) or not about.strip():
            problems.append(f"{label}/{sid}: snippet evidence needs quote and about")
    if tier == "metadata" and relation != "context":
        problems.append(
            f"{label}/{sid}: metadata_only evidence cannot be used as relation={relation!r}; metadata records only "
            f"existence/title/date, so it may only be relation=\"context\". Read the source (snippet_verified) or cite "
            f"another source to support or contradict this claim.")
    return problems


def without_fenced_code(text, preserve_offsets=False):
    """Handle standalone backtick/tilde fences, without parsing all Markdown."""
    lines, fence = [], None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})([^\r\n]*)", line)
        if fence:
            if (marker and marker[1][0] == fence[0]
                    and len(marker[1]) >= fence[1] and not marker[2].strip()):
                fence = None
            lines.append(re.sub(r"[^\r\n]", " ", line) if preserve_offsets else "")
        elif marker:
            fence = (marker[1][0], len(marker[1]))
            lines.append(re.sub(r"[^\r\n]", " ", line) if preserve_offsets else "")
        else:
            lines.append(line)
    return "".join(lines)


def citation_group(content):
    """Read S IDs, short ranges and comma/semicolon-delimited locators only."""
    if not re.match(r"^\s*S\d{3,}(?=\s*(?:[-–—,，;；、]|$))", content):
        if re.match(r"^\s*S\d{3,}\b", content):
            return set(), ["Unrecognized source citation form; use discrete [S001] with locators outside brackets"]
        return set(), []
    identifiers, warnings = set(), []
    pattern = r"(?:^|[,，;；、])\s*(S\d{3,})(?:\s*[-–—]\s*(S?\d{3,}))?(?=\s*(?:[,，;；、]|$))"
    for match in re.finditer(pattern, content):
        first, last = match.groups()
        identifiers.add(first)
        if last:
            last = last if last.startswith("S") else "S" + last
            identifiers.add(last)
            # Avoid unbounded expansion (and arbitrarily large integer parsing).
            if max(len(first), len(last)) > 20:
                warnings.append(f"Citation range {first}–{last} exceeds safe numeric size; endpoints only")
                continue
            start, end = int(first[1:]), int(last[1:])
            if not 0 <= end - start < MAX_CITATION_RANGE_IDS:
                warnings.append(f"Citation range {first}–{last} is descending or exceeds {MAX_CITATION_RANGE_IDS} IDs; endpoints only")
                continue
            width = min(len(first), len(last)) - 1
            if first != f"S{start:0{width}d}" or last != f"S{end:0{width}d}":
                warnings.append(f"Citation range {first}–{last} has inconsistent zero padding; endpoints only")
                continue
            identifiers.update(f"S{number:0{width}d}" for number in range(start, end + 1))
    mentioned = set(re.findall(r"(?<![A-Za-z0-9_])S\d{3,}(?![A-Za-z0-9_])", content))
    if mentioned - identifiers:
        warnings.append("Unparsed source IDs in citation: " + ", ".join(sorted(mentioned - identifiers)))
    return identifiers, warnings


def counts(text):
    return {
        "codepoints": len(text),
        "non_whitespace": len(re.sub(r"\s", "", text)),
        "han": len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U000323af]", text)),
        "latin_words": len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", text)),
    }


def manuscript_metrics(path):
    data = Path(path).read_bytes()
    text = data.decode("utf-8-sig")
    heading = re.search(rf"(?im)^[ \t]{{0,3}}(?:#{{1,6}}[ \t]+{REFERENCE_TITLES}{REFERENCE_SUFFIX}[ \t]*|\*\*{REFERENCE_TITLES}{REFERENCE_SUFFIX}\*\*[ \t]*)\r?$", without_fenced_code(text, preserve_offsets=True))
    body = text[:heading.start()] if heading else text
    references = text[heading.start():] if heading else ""
    body = without_fenced_code(body)
    citation_ids, citation_parse_warnings = set(), []
    for match in re.finditer(r"\[([^\[\]\r\n]+)\]", body):
        identifiers, warnings = citation_group(match[1])
        citation_ids.update(identifiers)
        citation_parse_warnings.extend(warnings)
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
    body = re.sub(r"\[([^\]]+)\]\(https?://[^)\s]+\)", r"\1", body)
    body = re.sub(r"https?://[^\s<>，。；！？、）\]]+", "", body)
    body = re.sub(r"\[([^\[\]\r\n]+)\]", lambda match: "" if citation_group(match[1])[0] else match[0], body)
    body = re.sub(r"\[(?:S\d{3,}|\d+)(?:\s*[,，;、–-]\s*(?:S)?\d+)*\]", "", body)
    body = re.sub(r"(?m)^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+|>\s*)", "", body)
    body = body.replace("**", "").replace("__", "").replace("`", "")
    return {
        "path": str(path), "sha256": hashlib.sha256(data).hexdigest(),
        "raw": counts(text), "body": counts(body), "references": counts(references),
        "reference_heading_found": bool(heading),
        "citation_ids": sorted(citation_ids),
        "citation_parse_warnings": sorted(set(citation_parse_warnings)),
        "count_scope": "Body excludes recognized reference section, URLs, fenced code, recognized citations and Markdown markers; headings/front matter remain. Latin words are not Chinese/Japanese word segmentation.",
    }


def audit(state, manuscript=None, delivery=False, minimums=None, process=False):
    errors, warnings = [], []
    if not isinstance(state, dict):
        return {"errors": ["State must be an object"], "warnings": [], "mechanical_pass": False}
    if state.get("version") != 1:
        errors.append("Unsupported or missing version")
    if state.get("task", {}).get("phase") not in PHASES:
        errors.append("Missing/invalid task.phase")
    tables = {}
    for name, pattern in ID_PATTERNS.items():
        records = state.get(name)
        if not isinstance(records, list):
            errors.append(f"{name} must be an array")
            records = []
        table = {}
        for record in records:
            if not isinstance(record, dict):
                errors.append(f"Invalid {name} record")
                continue
            identifier = record.get("id", "")
            if not re.fullmatch(pattern, str(identifier)):
                errors.append(f"Invalid {name} ID: {identifier}")
            if identifier in table:
                errors.append(f"Duplicate ID: {identifier}")
            table[identifier] = record
        tables[name] = table
    sources, claims = tables["sources"], tables["claims"]
    reviewed_citation_sources = set()
    claims_grade = {}
    for identifier, source in sources.items():
        access = source.get("access")
        if not isinstance(access, str) or access not in VALID_ACCESS:
            errors.append(f"{identifier}: invalid access (use one of {', '.join(sorted(VALID_ACCESS))})")
        if source.get("content") not in {"valid", "error_page", "login", "empty", "irrelevant", "not_checked"}:
            errors.append(f"{identifier}: invalid content")
        if not source.get("title") or not source.get("url"):
            errors.append(f"{identifier}: title and URL/file path required")
        if source.get("access") in FULL_CONTENT_ACCESS and source.get("content") == "valid" and not source.get("locator"):
            errors.append(f"{identifier}: valid opened/fulltext source needs a locator")
        if (source.get("access") == "fulltext_via_search" and
                not re.search(r"(?i)search|搜索|工具返回|full.?text", str(source.get("locator", "")))):
            errors.append(f"{identifier}: fulltext_via_search locator must say how full text was returned")
    for identifier, claim in claims.items():
        kind, decision = claim.get("kind"), claim.get("decision")
        if kind not in {"fact", "inference", "forecast"} or decision not in {"supported", "disputed", "insufficient"}:
            errors.append(f"{identifier}: invalid kind/decision")
        if not claim.get("text"):
            errors.append(f"{identifier}: empty claim")
        direct, opposing, families = [], [], set()
        reviewed_tiers, support_tiers = [], []
        edges = claim.get("evidence", [])
        if not isinstance(edges, list):
            errors.append(f"{identifier}: evidence must be an array")
            edges = []
        for edge in edges:
            if not isinstance(edge, dict):
                errors.append(f"{identifier}: invalid evidence edge")
                continue
            sid = edge.get("source_id")
            source = sources.get(sid)
            if source is None:
                errors.append(f"{identifier}: unknown source {sid}")
                continue
            relation = edge.get("relation")
            if relation not in {"supports", "contradicts", "context"}:
                errors.append(f"{identifier}: invalid relation")
            if not isinstance(edge.get("reviewed"), bool):
                errors.append(f"{identifier}/{sid}: reviewed must be boolean")
            if edge.get("reviewed"):
                if relation not in {"supports", "contradicts", "context"}:
                    continue
                tier = access_tier(source.get("access"))
                problems = reviewed_edge_errors(identifier, sid, source, edge, relation, tier)
                if problems:
                    errors.extend(problems)
                    continue
                reviewed_citation_sources.add(sid)
                reviewed_tiers.append(tier)
                if relation == "supports":
                    direct.append(sid)
                    support_tiers.append(tier)
                    if source.get("measurement_family"):
                        families.add(source["measurement_family"])
                elif relation == "contradicts":
                    opposing.append(sid)
                    support_tiers.append(tier)
        inferred = infer_evidence_grade(reviewed_tiers, support_tiers)
        declared = claim.get("evidence_grade")
        grade = inferred
        if declared is not None:
            if isinstance(declared, str) and declared.strip().upper() in EVIDENCE_GRADES:
                declared = declared.strip().upper()
                if GRADE_RANK[declared] < GRADE_RANK[inferred]:
                    # A claim cannot grade itself above its weakest reviewed support.
                    warnings.append(f"{identifier}: declared evidence_grade {declared} is stronger than the reviewed "
                                    f"evidence supports ({inferred}); keeping {inferred}")
                else:
                    grade = declared
            else:
                errors.append(f"{identifier}: invalid evidence_grade {declared!r}; use A/B/C/D")
        claims_grade[identifier] = grade
        dependencies = claim.get("depends_on", [])
        if not isinstance(dependencies, list):
            errors.append(f"{identifier}: depends_on must be an array")
            dependencies = []
        for cid in dependencies:
            if cid not in claims:
                errors.append(f"{identifier}: unknown premise {cid}")
            elif decision == "supported" and claims[cid].get("decision") != "supported":
                errors.append(f"{identifier}: supported conclusion depends on unresolved {cid}")
        if decision == "supported":
            if not direct and not (kind != "fact" and dependencies):
                errors.append(f"{identifier}: supported claim lacks reviewed support or explicit premises")
            if opposing and not claim.get("resolution"):
                errors.append(f"{identifier}: opposing evidence requires an explicit resolution")
            if grade in {"B", "C"}:
                warnings.append(f"{identifier}: supported on snippet/metadata-level evidence only; residual risk must be stated in the manuscript")
        if len(set(direct)) > 1 and len(families) < 2:
            warnings.append(f"{identifier}: multiple sources do not establish independent measurements; inspect lineage")
        if kind != "fact" and not claim.get("alternatives"):
            warnings.append(f"{identifier}: consider an alternative explanation/forecast condition")
    visiting, visited = set(), set()

    def walk(cid):
        if cid in visiting:
            errors.append(f"Claim dependency cycle at {cid}")
            return
        if cid in visited or cid not in claims:
            return
        visiting.add(cid)
        for parent in claims[cid].get("depends_on", []) if isinstance(claims[cid].get("depends_on", []), list) else []:
            walk(parent)
        visiting.remove(cid)
        visited.add(cid)

    for cid in claims:
        walk(cid)
    for qid, question in tables["questions"].items():
        if question.get("status") not in {"open", "answered", "limited"}:
            errors.append(f"{qid}: invalid status")
        for cid in question.get("claim_ids", []):
            if cid not in claims:
                errors.append(f"{qid}: unknown claim {cid}")
        if question.get("status") == "answered" and not question.get("claim_ids"):
            errors.append(f"{qid}: answered question has no claim")
    for aid, action in tables["actions"].items():
        if action.get("status") not in {"proposed", "executing", "completed", "failed"}:
            errors.append(f"{aid}: invalid action status")
        for field, table in [("question_ids", tables["questions"]), ("result_source_ids", sources), ("new_claim_ids", claims), ("changed_claim_ids", claims)]:
            for value in action.get(field, []):
                if value not in table:
                    errors.append(f"{aid}: unknown {field} {value}")
        if action.get("status") == "proposed" and (action.get("result_source_ids") or action.get("new_claim_ids") or action.get("changed_claim_ids")):
            errors.append(f"{aid}: unexecuted proposal cannot claim actual results")
    process_trace = None
    if process:
        research = [a for a in tables["actions"].values()
                    if a.get("status") in {"completed", "failed"}
                    and a.get("kind") in {"search", "read", "extract", "verify", "compute", "revise"}]
        gaps = [a for a in research if a.get("gap")]
        linked = [a for a in research if a.get("new_claim_ids") or a.get("changed_claim_ids")]
        traceable = [a for a in linked if a.get("gap") and a.get("summary")
                     and (a.get("result_source_ids") or a.get("raw_file") or a.get("request_ref"))]
        process_trace = {"closed_research_records": len(research), "with_gap": len(gaps),
                         "with_claim_links": len(linked), "with_gap_evidence_and_claim_links": len(traceable),
                         "scope": "Record traceability only; inspect actual observations and judgment changes manually. A batch may cover many calls."}
        if len(research) >= 2:
            if not gaps:
                warnings.append("Process trace: research actions have no explicit gaps; inspect whether next actions followed observed evidence")
            if not traceable:
                warnings.append("Process trace: no action links a gap, evidence reference and claim; retain key judgment updates without inventing changes")
    metrics = manuscript_metrics(manuscript) if manuscript else None
    if metrics:
        for warning in metrics["citation_parse_warnings"]:
            errors.append(f"Manuscript citation not fully parsed: {warning}")
        for sid in metrics["citation_ids"]:
            if sid not in sources:
                errors.append(f"Manuscript cites undefined source {sid}")
            elif sid not in reviewed_citation_sources:
                errors.append(f"Manuscript source {sid} has no valid reviewed claim edge")
            elif access_tier(sources[sid].get("access")) != "full_text":
                warnings.append(f"Manuscript source {sid} is cited on {access_tier(sources[sid].get('access'))}-level "
                                f"evidence only; the residual risk belongs in the manuscript")
        for metric, threshold in (minimums or {}).items():
            if threshold and metrics["body"][metric] < threshold:
                errors.append(f"Body {metric}={metrics['body'][metric]} below {threshold}")
    status = state.get("delivery", {}).get("status")
    if status not in {"draft", "partial", "validated"}:
        errors.append("Invalid delivery.status")
    if delivery:
        if not manuscript:
            errors.append("Delivery check requires an actual manuscript")
        if status == "draft":
            errors.append("Delivery is still draft")
        if status == "validated":
            for qid, question in tables["questions"].items():
                if question.get("critical") and question.get("status") != "answered":
                    errors.append(f"{qid}: critical question unresolved in validated delivery")
            if not tables["questions"] or not claims:
                errors.append("Validated delivery requires questions and claims")
    evidence_mix = {tier: 0 for tier in EVIDENCE_TIERS}
    for source in sources.values():
        tier = access_tier(source.get("access"))
        # An unrecognized access value cannot attest to any readable content.
        evidence_mix[tier if tier in evidence_mix else "none"] += 1
    full_text_supported = sum(1 for cid, grade in claims_grade.items()
                              if grade == "A" and claims[cid].get("decision") == "supported")
    snippet_only_supported = sum(1 for cid, grade in claims_grade.items()
                                 if grade in {"B", "C"} and claims[cid].get("decision") == "supported")
    return {
        "mechanical_pass": not errors, "delivery_status": status,
        "errors": errors, "warnings": warnings, "manuscript": metrics,
        "completed_actions": sum(a.get("status") == "completed" for a in tables["actions"].values()),
        "proposed_actions": sum(a.get("status") == "proposed" for a in tables["actions"].values()),
        "process_trace": process_trace,
        "claims_grade": claims_grade,
        "evidence_mix": evidence_mix,
        "full_text_supported_claims": full_text_supported,
        "snippet_only_supported_claims": snippet_only_supported,
        "scope": "Structural checks and actual file counts; not semantic support, factual truth, independence proof or "
                 "model-quality evaluation. evidence_grade is inferred from the weakest reviewed support tier unless the "
                 "claim declares one (A=full_text, B=snippet, C=context/metadata only, D=no reviewed edge); a declared "
                 "grade weaker than the evidence is honoured, a stronger one is refused with a warning. A B/C grade on "
                 "a supported claim is a warning, not a structural error, and its residual risk must be written into the "
                 "manuscript. evidence_mix counts sources by access tier.",
    }


def _configure_stdio():
    """Windows consoles default to GBK; keep every JSON line valid UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass


def main():
    _configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--question", required=True)
    init.add_argument("--out", required=True)
    check = sub.add_parser("check")
    check.add_argument("state", nargs="?", default=None)
    check.add_argument("--state", dest="state_flag", default=None, help="Path to research-state.json (alias for positional state)")
    check.add_argument("--manuscript")
    check.add_argument("--delivery", action="store_true")
    check.add_argument("--process", action="store_true", help="Warn about missing links in multi-round action records; not a quality score")
    check.add_argument("--min-han", type=int, default=0)
    check.add_argument("--min-nonspace", type=int, default=0)
    check.add_argument("--min-words", type=int, default=0)
    args = parser.parse_args()
    try:
        if args.command == "init":
            state = {"version": 1, "task": {"question": args.question, "as_of": None, "phase": "researching"}, "questions": [], "sources": [], "claims": [], "actions": [], "delivery": {"status": "draft"}}
            with Path(args.out).open("x", encoding="utf-8") as handle:
                json.dump(state, handle, ensure_ascii=False, indent=2)
            print(json.dumps({"created": args.out}))
            return 0
        state_target = args.state_flag or args.state
        if not state_target:
            parser.error("check requires positional state path or --state PATH")
        state = json.loads(Path(state_target).read_text(encoding="utf-8-sig"))
        result = audit(state, args.manuscript, args.delivery, {"han": args.min_han, "non_whitespace": args.min_nonspace, "latin_words": args.min_words}, process=args.process)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["mechanical_pass"] else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"error": str(exc), "mechanical_pass": False}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
