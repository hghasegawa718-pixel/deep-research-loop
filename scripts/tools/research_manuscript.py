"""Assemble actual UTF-8 chapters into a durable, mechanically checked article.

No text generation, fetching, evidence scoring, or semantic approval occurs here.
One coordinator owns mutations; an exclusive lock rejects concurrent writers.
Never delete a lock automatically: inspect a crashed coordinator before recovery.

CLI examples (all paths may be absolute)::

  python research_manuscript.py --dir manuscript init --question "Question" \
      --title "Article title" --ledger research-state.json --language zh
  python research_manuscript.py --dir manuscript commit opening --file opening.md \
      --source-ids S001 --claim-ids C001
  python research_manuscript.py --dir manuscript status
  python research_manuscript.py --dir manuscript assemble
  python research_manuscript.py --dir manuscript assemble --partial-reason "Evidence limit..."
  python research_manuscript.py --dir manuscript check

init accepts --outline sections.json, a JSON array of {id,title,role,required}.
Deep outlines require opening/scope/conclusion and at least three analysis chapters;
brief mode explicitly relaxes that structure. --target-length/--min-length and
--length-metric han|latin_words|non_whitespace set an explicit editorial budget.
Default deep planning targets are 3,000 Han or 1,200 Latin words, with no implicit
length floor. Explicit user length contracts remain enforceable and persisted.
Missing chapters, unknown citations, unsafe markup, changed snapshots and a changed
ledger question always block assembly. A stated partial reason permits a complete
set of shorter chapters to produce assembled_partial, never semantic validation.

Python API: Manuscript(directory).init(...), .commit(...), .assemble(...),
.status(), .check(); exceptions are ManuscriptError. plan.json stores bindings,
versioned chapter copies and citation numbers; result.json is the latest manifest.
drafts/vNNNN/article.md and result.json preserve every successful assembly.
The editable input chapter is copied; later input edits do not mutate its commit.
"""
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
import html
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlsplit

from research_ledger import citation_group, counts, without_fenced_code


class ManuscriptError(ValueError):
    """A structural or integrity condition prevents a manuscript operation."""


PLAN_SCHEMA = "research-manuscript-plan-v1"
RESULT_SCHEMA = "research-manuscript-result-v1"
METRICS = {"han", "latin_words", "non_whitespace"}
ROLES = {"opening", "scope", "analysis", "conclusion", "appendix", "other"}
SCOPE = ("Mechanical chapter completeness, byte integrity, literal citation closure "
         "and measured length only; not semantic support, source truth, prose quality "
         "or research validation. Body excludes headings, bibliography, fenced code, "
         "URLs, citations and Markdown markers; inline code text remains.")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def plan_content_sha256(plan):
    """Stable current-content binding; excludes history and assembly metadata."""
    payload = {key: plan[key] for key in
               ("question_sha256", "title", "language", "style", "mode", "length")}
    payload["sections"] = [
        {**{key: section[key] for key in ("id", "title", "role", "required")},
         "commit_sha256": section["commits"][-1]["sha256"] if section["commits"] else None}
        for section in plan["sections"]]
    payload["citation_numbers"] = plan["citation_numbers"]
    return sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8"))


def _text(value, name):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ManuscriptError(name + " must be nonempty text")
    return value.strip()


def _one_line(value, name):
    value = _text(value, name)
    if "\n" in value or "\r" in value:
        raise ManuscriptError(name + " must fit on one line")
    return value


def _md(value):
    return re.sub(r"([\\`*{}_\[\]()<>#!|])", r"\\\1", str(value))


def _without_inline_code(text):
    """Mask inline code spans while preserving offsets and line breaks."""
    pattern = re.compile(r"(?<!`)(`+)(?!`)[^`\r\n]*?(?<!`)\1(?!`)")
    return pattern.sub(lambda match: re.sub(r"[^\r\n]", " ", match.group(0)), text)


def _source_location(value):
    """Only inert local paths or HTTP(S), never active or credentialed links."""
    value = _one_line(value, "Source URL/path")
    if any(ord(char) < 32 for char in value) or any(c in value for c in '<>"`'):
        raise ManuscriptError("Unsafe source URL/path")
    if re.match(r"^[A-Za-z]:[\\/]", value) or value.startswith(("/", "\\")):
        return "local", value
    parsed = urlsplit(value)
    if parsed.scheme:
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise ManuscriptError("Source links must use http or https, or a local path")
        if parsed.username is not None or parsed.password is not None:
            raise ManuscriptError("Credentialed source URLs are not accepted")
        if any(c.isspace() for c in value):
            raise ManuscriptError("Whitespace in source URL")
        return "url", value.replace("(", "%28").replace(")", "%29")
    # Relative file paths from the existing source registry are printed as text.
    return "local", value


def _validate_markup(text):
    visible = _without_inline_code(without_fenced_code(text))
    if re.search(r"(?m)^\s{0,3}\[S\d{3,}\]:", visible):
        raise ManuscriptError("Source reference definitions are reserved for the actual ledger registry")
    if re.search(r"\[S\d{3,}\]\s*\(", visible):
        raise ManuscriptError("Use standalone stable source citations; source links come from the ledger registry")
    # Raw HTML is neither required nor trusted by this portable article format.
    if re.search(r"<!|<(?!https?://)/?[A-Za-z][A-Za-z0-9:-]*(?=[\s/>])", visible, re.I):
        raise ManuscriptError("Raw HTML is not accepted in manuscript chapters")
    for link in re.findall(r"\]\(\s*([^)]*)\)|^\s{0,3}\[[^\]]+\]:\s*(\S+)|<([^<>\n]+)>", visible, re.M):
        target = next((part for part in link if part), "").lstrip("<")
        target = re.sub(r"\\([!\"#$%&'()*+,\-./:;<=>?@\[\]^_`{|}~\\])", r"\1", html.unescape(target))
        compact = re.sub(r"[\s\x00-\x20]", "", unquote(target))
        scheme = re.match(r"(?i)^([a-z][a-z0-9+.-]*):", compact)
        if scheme and scheme[1].lower() not in {"http", "https"}:
            raise ManuscriptError("Unsafe link scheme in manuscript chapter")
    if re.search(r"(?im)^\s{0,3}#{1,6}\s+(?:参考文献|参考资料|References|Bibliography|Sources)(?:\s|$|[:：])", visible):
        raise ManuscriptError("Chapter must not contain its own bibliography; references are assembled from the ledger")


def _citations(text):
    found = set()
    for match in re.finditer(r"\[([^\[\]\r\n]+)\]", _without_inline_code(without_fenced_code(text))):
        ids, warnings = citation_group(match[1])
        if warnings:
            raise ManuscriptError("Unparsed citation: " + "; ".join(warnings))
        found.update(ids)
    return found


def _rewrite_citations(text, numbers):
    """Use the shared fence mask so literal examples keep their original bytes."""
    mask = _without_inline_code(without_fenced_code(text, preserve_offsets=True))
    replacements = []
    for match in re.finditer(r"\[([^\[\]\r\n]+)\]", mask):
        ids, warnings = citation_group(match[1])
        if warnings:
            raise ManuscriptError("Unparsed citation: " + "; ".join(warnings))
        if ids:
            # Reference-style links display numbered citations while retaining
            # stable IDs for the existing research_ledger manuscript audit.
            rendered = " ".join(f"[{numbers[sid]}][{sid}]" for sid in sorted(ids, key=numbers.get))
            replacements.append((match.start(), match.end(), rendered))
    for start, end, replacement in reversed(replacements):
        text = text[:start] + replacement + text[end:]
    return text


def _body_and_headings(text):
    text = without_fenced_code(text)
    lines, headings = [], []
    raw_lines = text.splitlines(keepends=True)
    index = 0
    while index < len(raw_lines):
        line = raw_lines[index]
        if re.match(r"^\s{0,3}#{1,6}\s", line):
            headings.append(line)
        elif index + 1 < len(raw_lines) and re.match(r"^\s{0,3}(?:={3,}|-{3,})\s*$", raw_lines[index + 1]) and line.strip():
            headings.extend((line, raw_lines[index + 1]))
            index += 1
        else:
            lines.append(line)
        index += 1
    body = "".join(lines)
    body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
    body = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", body)
    body = re.sub(r"https?://[^\s<>，。；！？、）\]]+", "", body)
    body = re.sub(r"\[(?:S\d{3,}|\d+)(?:\s*[,，;、–—-]\s*(?:S)?\d+)*\]", "", body)
    body = re.sub(r"(?m)^\s*(?:[-*+]\s+|\d+[.)]\s+|>\s*)", "", body)
    body = body.replace("**", "").replace("__", "").replace("`", "")
    return body, "".join(headings)


def _duplicate_errors(chapters):
    seen_sections, seen_paragraphs, errors = {}, {}, []
    for sid, text in chapters:
        body, _ = _body_and_headings(text)
        normalized = re.sub(r"\s+", "", body).casefold()
        if len(normalized) >= 40:
            if normalized in seen_sections:
                errors.append(f"Repeated chapter body: {seen_sections[normalized]} and {sid}")
            seen_sections[normalized] = sid
        for paragraph in re.split(r"\n\s*\n", body):
            normalized = re.sub(r"\s+", "", paragraph).casefold()
            if len(normalized) < 80:
                continue
            if normalized in seen_paragraphs:
                errors.append(f"Repeated body paragraph in {seen_paragraphs[normalized]} and {sid}")
            seen_paragraphs[normalized] = sid
        # Catch a repeated sentence used as one giant paragraph without trying
        # to judge whether different prose is substantively original.
        sentence_runs, previous_sentence, run_length = set(), None, 0
        for sentence in re.split(r"(?<=[。！？.!?])\s*|\n+", body):
            sentence = re.sub(r"\s+", "", sentence).casefold()
            if not sentence:
                continue
            run_length = run_length + 1 if sentence == previous_sentence else 1
            previous_sentence = sentence
            if len(sentence) >= 12 and run_length >= 3:
                sentence_runs.add(sentence)
        if sentence_runs:
            errors.append("Repeated consecutive body sentence in " + sid)
    return sorted(set(errors))


def _default_sections(brief, chinese=True):
    entries = [("opening", "引言", "opening"), ("scope", "问题、范围与方法", "scope"),
               ("analysis-1", "证据与主要发现", "analysis")]
    if not brief:
        entries += [("analysis-2", "机制、比较与解释", "analysis"),
                    ("analysis-3", "反证、限制与不确定性", "analysis")]
    entries.append(("conclusion", "结论与后续问题", "conclusion"))
    if not chinese:
        titles = {"opening": "Introduction", "scope": "Question, scope and method",
                  "analysis-1": "Evidence and findings", "analysis-2": "Mechanisms and comparisons",
                  "analysis-3": "Counterevidence, limitations and uncertainty", "conclusion": "Conclusions and open questions"}
        entries = [(sid, titles[sid], role) for sid, _, role in entries]
    return [{"id": sid, "title": title, "role": role, "required": True} for sid, title, role in entries]


class Manuscript:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.plan_path = self.directory / "plan.json"

    @contextmanager
    def _lock(self):
        lock = self.directory / ".manuscript.lock"
        try:
            with lock.open("x", encoding="utf-8") as handle:
                handle.write(str(os.getpid()) + "\n")
        except FileExistsError as exc:
            raise ManuscriptError("Manuscript coordinator lock exists; do not automatically remove it") from exc
        try:
            yield
        finally:
            lock.unlink()

    def _managed_path(self, relative):
        relative_path = Path(relative)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ManuscriptError("Managed path must be relative and confined")
        candidate = self.directory / relative_path
        if not candidate.resolve().is_relative_to(self.directory):
            raise ManuscriptError("Managed path escapes manuscript directory")
        current = candidate
        while current != self.directory:
            if current.is_symlink():
                raise ManuscriptError("Managed paths cannot use symbolic links")
            current = current.parent
        return candidate

    @staticmethod
    def _exclusive_write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())

    @staticmethod
    def _atomic_write(path, data):
        if path.is_symlink():
            raise ManuscriptError("Refusing to replace a symbolic link")
        descriptor, temporary = tempfile.mkstemp(prefix=".manuscript-", dir=path.parent)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _load(self):
        if self.plan_path.is_symlink():
            raise ManuscriptError("Plan cannot be a symbolic link")
        raw = self.plan_path.read_bytes()
        plan = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(plan, dict) or plan.get("schema") != PLAN_SCHEMA:
            raise ManuscriptError("Unsupported manuscript plan")
        if sha256(plan["question"].encode("utf-8")) != plan.get("question_sha256"):
            raise ManuscriptError("Question binding in plan is corrupt")
        return raw, plan

    def _save_plan(self, plan, previous):
        revision = plan["revision"] + 1
        archive = self._managed_path(f"plan-history/v{revision - 1:04d}.json")
        self._exclusive_write(archive, previous)
        plan["revision"] = revision
        self._atomic_write(self.plan_path, json_bytes(plan))

    @staticmethod
    def _ledger(path, question):
        raw = Path(path).read_bytes()
        ledger = json.loads(raw.decode("utf-8-sig"))
        if ledger.get("task", {}).get("question") != question:
            raise ManuscriptError("Ledger question changed or does not match the bound manuscript question")
        sources, claims = {}, {}
        for label, records, table, pattern in (("source", ledger.get("sources"), sources, r"S\d{3,}"),
                                                ("claim", ledger.get("claims"), claims, r"C\d{3,}")):
            if not isinstance(records, list):
                raise ManuscriptError("Ledger " + label + " registry must be an array")
            for record in records:
                if not isinstance(record, dict) or not re.fullmatch(pattern, str(record.get("id", ""))):
                    raise ManuscriptError("Invalid ledger " + label + " ID")
                identifier = record["id"]
                if identifier in table:
                    raise ManuscriptError("Duplicate ledger ID: " + identifier)
                table[identifier] = record
        return raw, ledger, sources, claims

    def init(self, question, title, ledger_path, language="zh", style="researched_article",
             mode=None, sections=None, target=None, minimum=None, length_metric=None):
        question = _text(question, "Question")
        title = _one_line(title, "Title")
        language = _one_line(language, "Language")
        style = _one_line(style, "Style")
        mode_explicit = mode is not None
        mode = mode or "deep"
        if mode not in {"deep", "brief"}:
            raise ManuscriptError("Mode must be deep or brief")
        ledger_path = str(Path(ledger_path).resolve())
        self._ledger(ledger_path, question)
        metric = length_metric or ("han" if language.lower().startswith("zh") else "latin_words")
        if metric not in METRICS:
            raise ManuscriptError("Unknown length metric")
        chinese = language.lower().startswith("zh")
        default_target = (1200 if chinese else 500) if mode == "brief" else (3000 if chinese else 1200)
        default_minimum = 0
        target_explicit = target is not None
        minimum_explicit = minimum is not None
        metric_explicit = length_metric is not None
        target = default_target if target is None else target
        minimum = default_minimum if minimum is None else minimum
        if type(target) is not int or type(minimum) is not int or minimum < 0 or target <= 0 or target < minimum:
            raise ManuscriptError("Length budget requires 0 <= minimum <= positive target")
        sections = _default_sections(mode == "brief", chinese) if sections is None else sections
        if not isinstance(sections, list) or not sections:
            raise ManuscriptError("Outline must be a nonempty array")
        result_sections, seen = [], set()
        for section in sections:
            if not isinstance(section, dict):
                raise ManuscriptError("Invalid section")
            sid = section.get("id", "")
            if not isinstance(sid, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", sid) or sid in seen:
                raise ManuscriptError("Section ID invalid or duplicated: " + str(sid))
            seen.add(sid)
            role = section.get("role")
            required = section.get("required", True)
            if role not in ROLES or type(required) is not bool:
                raise ManuscriptError("Invalid section role/required flag")
            result_sections.append({"id": sid, "title": _one_line(section.get("title"), "Section title"),
                                    "role": role, "required": required, "commits": []})
        if mode == "deep":
            roles = [s["role"] for s in result_sections if s["required"]]
            if any(role not in roles for role in ("opening", "scope", "conclusion")) or roles.count("analysis") < 3:
                raise ManuscriptError("Deep outline needs required opening, scope, conclusion and at least three analysis chapters")
        if self.directory.exists() and any(self.directory.iterdir()):
            raise ManuscriptError("Init requires a new or empty manuscript directory; existing files are never overwritten")
        self.directory.mkdir(parents=True, exist_ok=True)
        with self._lock():
            length = {"metric": metric, "target": target, "minimum": minimum,
                      "selection": {"mode": "explicit" if mode_explicit else "recommended_default",
                                    "target": "explicit_user" if target_explicit else "recommended_default",
                                    "minimum": "explicit_user" if minimum_explicit else "disabled_by_default",
                                    "metric": "explicit" if metric_explicit else "language_default"},
                      "enforcement": {"target": "soft_report_only", "minimum": "explicit_floor"}}
            chapter_rules = [
                "Every chapter, including an appendix, must not contain its own bibliography/reference heading.",
                "Raw HTML and active non-HTTP(S) link schemes are rejected outside fenced and inline code.",
                "Stable [S###] citations must resolve to reviewed claim edges in the ledger.",
                "After assembly, run `proofread --review-file` on the complete latest article before delivery.",
            ]
            plan = {"schema": PLAN_SCHEMA, "revision": 1, "question": question,
                    "question_sha256": sha256(question.encode("utf-8")), "title": title,
                    "language": language, "style": style, "mode": mode, "ledger_path": ledger_path,
                    "length": length, "chapter_rules": chapter_rules,
                    "sections": result_sections, "citation_numbers": {}, "assemblies": []}
            self._exclusive_write(self.plan_path, json_bytes(plan))
        return {"created": str(self.plan_path), "question_sha256": plan["question_sha256"],
                "sections": [{k: s[k] for k in ("id", "title", "role", "required")} for s in result_sections],
                "length": plan["length"], "chapter_rules": chapter_rules, "scope": SCOPE}

    def _history_errors(self, plan):
        errors = []
        for section in plan["sections"]:
            for commit in section["commits"]:
                path = self._managed_path(commit["path"])
                try:
                    raw = path.read_bytes()
                    if sha256(raw) != commit["sha256"] or len(raw) != commit["bytes"]:
                        errors.append("Committed chapter hash/size changed: " + commit["path"])
                except OSError:
                    errors.append("Committed chapter missing: " + commit["path"])
        return errors

    def _inspect(self, plan):
        ledger_raw, _, sources, claims = self._ledger(plan["ledger_path"], plan["question"])
        errors, chapters, toc, missing = self._history_errors(plan), [], [], []
        numbers = plan["citation_numbers"]
        if (not isinstance(numbers, dict) or any(not re.fullmatch(r"S\d{3,}", str(sid)) or type(n) is not int or n < 1 for sid, n in numbers.items())
                or len(set(numbers.values())) != len(numbers)):
            raise ManuscriptError("Invalid persistent citation numbering")
        for section in plan["sections"]:
            commits = section["commits"]
            if not commits:
                if section["required"]:
                    missing.append(section["id"])
                continue
            commit = commits[-1]
            path = self._managed_path(commit["path"])
            if not path.is_file():
                continue
            text = path.read_bytes().decode("utf-8-sig")
            _validate_markup(text)
            cited = _citations(text)
            for sid in sorted(set(commit["source_ids"]) | cited):
                if sid not in sources:
                    errors.append("Undefined source: " + sid)
                elif not sources[sid].get("title") or not sources[sid].get("url"):
                    errors.append("Source needs actual title and URL/path: " + sid)
                else:
                    _source_location(sources[sid]["url"])
                if sid in cited and sid not in numbers:
                    errors.append("Source has no persistent citation number: " + sid)
            for cid in commit["claim_ids"]:
                if cid not in claims:
                    errors.append("Undefined claim: " + cid)
            if not cited.issubset(set(commit["source_ids"])):
                errors.append("Committed source metadata does not contain chapter citations: " + section["id"])
            chapters.append((section["id"], text))
            toc.append({**{key: section[key] for key in ("id", "title", "role", "required")},
                        "path": str(path), "relative_path": commit["path"], "sha256": commit["sha256"]})
        errors += _duplicate_errors(chapters)
        errors += ["Required chapter not committed: " + sid for sid in missing]
        return ledger_raw, sources, chapters, toc, missing, errors

    def commit(self, section_id, file, source_ids=(), claim_ids=()):
        with self._lock():
            previous, plan = self._load()
            _, _, sources, claims = self._ledger(plan["ledger_path"], plan["question"])
            section = next((s for s in plan["sections"] if s["id"] == section_id), None)
            if section is None:
                raise ManuscriptError("Unknown section: " + section_id)
            # Check every historical snapshot, but missing future chapters is expected.
            existing_errors = self._history_errors(plan)
            if existing_errors:
                raise ManuscriptError("; ".join(existing_errors))
            input_path = Path(file).resolve()
            raw = input_path.read_bytes()
            text = raw.decode("utf-8-sig")
            if not text.strip():
                raise ManuscriptError("Cannot commit an empty chapter")
            _validate_markup(text)
            cited = _citations(text)
            source_ids = sorted(set(source_ids) | cited)
            claim_ids = sorted(set(claim_ids))
            for sid in source_ids:
                if sid not in sources:
                    raise ManuscriptError("Undefined source: " + sid)
                _text(sources[sid].get("title"), "Source title")
                _source_location(sources[sid].get("url"))
            for cid in claim_ids:
                if cid not in claims:
                    raise ManuscriptError("Undefined claim: " + cid)
            for sid in sorted(cited):
                if sid not in plan["citation_numbers"]:
                    plan["citation_numbers"][sid] = max(plan["citation_numbers"].values(), default=0) + 1
            version = len(section["commits"]) + 1
            while self._managed_path(f"chapters/{section_id}/v{version:04d}.md").exists():
                version += 1
            relative = f"chapters/{section_id}/v{version:04d}.md"
            path = self._managed_path(relative)
            self._exclusive_write(path, raw)
            commit = {"version": version, "path": relative, "sha256": sha256(raw), "bytes": len(raw),
                      "source_ids": source_ids, "claim_ids": claim_ids, "input_path": str(input_path)}
            section["commits"].append(commit)
            self._save_plan(plan, previous)
            return {"section_id": section_id, **commit, "committed_path": str(path),
                    "plan_content_sha256": plan_content_sha256(plan)}

    def assemble(self, partial_reason=None):
        if partial_reason is not None:
            partial_reason = _text(partial_reason, "Partial reason")
        with self._lock():
            previous, plan = self._load()
            pointer = self.directory / "result.json"
            if pointer.exists() or pointer.is_symlink():
                if pointer.is_symlink() or not plan["assemblies"]:
                    raise ManuscriptError("Refusing to overwrite an unregistered result.json")
                registered_manifest = self._managed_path(plan["assemblies"][-1]["manifest_path"])
                if pointer.read_bytes() != registered_manifest.read_bytes():
                    raise ManuscriptError("Refusing to overwrite changed or user-owned result.json")
            ledger_raw, sources, chapters, toc, missing, errors = self._inspect(plan)
            if errors:
                raise ManuscriptError("; ".join(errors))
            sections = {s["id"]: s for s in plan["sections"]}
            title_text = "# " + _md(plan["title"]) + "\n\n"
            pieces = [title_text]
            body_texts, heading_texts, used = [], [title_text], set()
            for sid, text in chapters:
                heading = "## " + _md(sections[sid]["title"]) + "\n\n"
                pieces += [heading, _rewrite_citations(text.rstrip(), plan["citation_numbers"]) + "\n\n"]
                body, nested_headings = _body_and_headings(text)
                body_texts.append(body)
                heading_texts.extend((heading, nested_headings))
                used.update(_citations(text))
            metric = plan["length"]["metric"]
            body_counts = counts("\n\n".join(body_texts))
            actual = body_counts[metric]
            minimum_met = actual >= plan["length"]["minimum"]
            if not minimum_met and partial_reason is None:
                raise ManuscriptError(f"Body {metric}={actual} below minimum {plan['length']['minimum']}; complete the article or give an explicit partial reason")
            references = "## 参考文献\n\n" if plan["language"].lower().startswith("zh") else "## References\n\n"
            for sid in sorted(used, key=plan["citation_numbers"].get):
                source = sources[sid]
                location_kind, location = _source_location(source["url"])
                title = _md(_one_line(source["title"], "Source title"))
                rendered = f"[{title}]({location})" if location_kind == "url" else title + " — " + _md(location)
                references += f"[{plan['citation_numbers'][sid]}] {rendered} · {sid}\n\n"
            for sid in sorted(used, key=plan["citation_numbers"].get):
                kind, location = _source_location(sources[sid]["url"])
                destination = location if kind == "url" else ("#参考文献" if plan["language"].lower().startswith("zh") else "#references")
                references += f"[{sid}]: {destination}\n"
            pieces.append(references)
            article = "".join(pieces).encode("utf-8")
            version = max((a["version"] for a in plan["assemblies"]), default=0) + 1
            while self._managed_path(f"drafts/v{version:04d}").exists():
                version += 1
            relative = f"drafts/v{version:04d}/article.md"
            manifest_relative = f"drafts/v{version:04d}/result.json"
            artifact_path = self._managed_path(relative)
            signature = plan_content_sha256(plan)
            result = {"schema": RESULT_SCHEMA, "status": "assembled_partial" if partial_reason else "assembled_full",
                      "mechanical_pass": True, "quality_status": "not_semantically_validated",
                      **{k: plan[k] for k in ("question", "question_sha256", "title", "language", "style", "mode")},
                      "version": version, "artifact_path": str(artifact_path), "artifact_relative_path": relative,
                      "artifact_bytes": len(article), "sha256": sha256(article),
                      "ledger_path": plan["ledger_path"], "ledger_sha256": sha256(ledger_raw),
                      "ledger_question_sha256": plan["question_sha256"], "plan_sha256": sha256(previous),
                      "plan_content_sha256": signature, "partial_reason": partial_reason,
                      "counts": {"body": body_counts, "headings": counts("".join(heading_texts)),
                                 "references": counts(references), "raw": counts(article.decode("utf-8"))},
                      "length": {**plan["length"], "actual": actual, "minimum_met": minimum_met,
                                 "target_met": actual >= plan["length"]["target"]},
                      "required_sections": [s["id"] for s in plan["sections"] if s["required"]],
                      "missing_sections": missing, "toc": toc,
                      "chapter_rules": plan.get("chapter_rules", []),
                      "citation_numbers": {sid: plan["citation_numbers"][sid] for sid in sorted(used)},
                      "scope": SCOPE}
            self._exclusive_write(artifact_path, article)
            self._exclusive_write(self._managed_path(manifest_relative), json_bytes(result))
            plan["assemblies"].append({"version": version, "path": relative, "manifest_path": manifest_relative,
                                       "sha256": result["sha256"], "plan_content_sha256": signature})
            self._save_plan(plan, previous)
            self._atomic_write(pointer, json_bytes(result))
            return result

    def status(self):
        _, plan = self._load()
        ledger_raw, _, chapters, toc, missing, errors = self._inspect(plan)
        latest = None
        proofreading = {"available": False, "state": "not_recorded"}
        if plan["assemblies"]:
            registered = plan["assemblies"][-1]
            try:
                latest = json.loads(self._managed_path(registered["manifest_path"]).read_text(encoding="utf-8-sig"))
                artifact = self._managed_path(registered["path"]).read_bytes()
                if sha256(artifact) != registered["sha256"] or sha256(artifact) != latest["sha256"] or len(artifact) != latest["artifact_bytes"]:
                    errors.append("Assembled article hash/size changed")
                if latest["plan_content_sha256"] != plan_content_sha256(plan):
                    errors.append("Latest article is stale after chapter/settings change")
                if latest["ledger_sha256"] != sha256(ledger_raw):
                    errors.append("Latest article source registry binding is stale")
                pointer = self.directory / "result.json"
                if pointer.is_symlink() or pointer.read_bytes() != self._managed_path(registered["manifest_path"]).read_bytes():
                    errors.append("Latest result pointer is missing or differs from its registered manifest")
                proof_path = self._managed_path(f"proofreading/v{latest['version']:04d}.json")
                if proof_path.is_file():
                    proof = json.loads(proof_path.read_text(encoding="utf-8-sig"))
                    if (proof.get("manuscript_sha256") != latest["sha256"]
                            or proof.get("manuscript_version") != latest["version"]):
                        proofreading = {"available": False, "state": "stale",
                                        "message": "Proofreading receipt does not bind the latest assembly"}
                    else:
                        proofreading = {"available": True, "state": "recorded",
                                        "reviewer_type": proof.get("reviewer_type"),
                                        "reviewer": proof.get("reviewer"),
                                        "path": str(proof_path),
                                        "sha256": sha256(proof_path.read_bytes())}
                else:
                    proofreading = {"available": False, "state": "not_recorded"}
            except (OSError, ValueError, KeyError) as exc:
                errors.append("Assembled article/manifest missing or invalid: " + str(exc))
        return {"schema": "research-manuscript-status-v1", "mechanical_pass": not errors,
                "status": latest["status"] if latest else "drafting", "question": plan["question"],
                "question_sha256": plan["question_sha256"], "plan_path": str(self.plan_path),
                "plan_content_sha256": plan_content_sha256(plan), "length": plan["length"],
                "committed_sections": [sid for sid, _ in chapters], "required_sections": [s["id"] for s in plan["sections"] if s["required"]],
                "missing_sections": missing, "toc": toc, "errors": errors,
                "chapter_rules": plan.get("chapter_rules", []), "proofreading": proofreading,
                "latest_result": latest, "quality_status": "not_semantically_validated", "scope": SCOPE}

    def proofread(self, review_file):
        """Bind a declared full-article proofreading pass to the latest assembly."""
        review_path = Path(review_file).resolve(strict=True)
        review_raw = review_path.read_bytes()
        if not review_raw or len(review_raw) > 256 * 1024:
            raise ManuscriptError("Proofreading review must be bounded and nonempty")
        review = json.loads(review_raw.decode("utf-8-sig"))
        with self._lock():
            _, plan = self._load()
            if not plan["assemblies"]:
                raise ManuscriptError("Proofread requires an actual assembled article")
            registered = plan["assemblies"][-1]
            article_path = self._managed_path(registered["path"])
            article_raw = article_path.read_bytes()
            manifest = json.loads(self._managed_path(registered["manifest_path"]).read_text(encoding="utf-8-sig"))
            if sha256(article_raw) != registered["sha256"] or manifest.get("sha256") != registered["sha256"]:
                raise ManuscriptError("Latest assembled article changed; assemble and review it again")
            reviewer_type = review.get("reviewer_type")
            if reviewer_type not in {"external_model", "user_review", "session_self_declared"}:
                raise ManuscriptError("Reviewer type must be external_model, user_review or session_self_declared")
            if not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip():
                raise ManuscriptError("Proofreading requires a named reviewer/process")
            if review.get("manuscript_sha256") != registered["sha256"]:
                raise ManuscriptError("Proofreading review does not bind the latest article SHA256")
            if not isinstance(review.get("notes"), str) or not review["notes"].strip():
                raise ManuscriptError("Proofreading requires substantive notes")
            checked = review.get("checked")
            if (not isinstance(checked, dict)
                    or not all(checked.get(key) is True for key in
                               ("full_article_read", "paragraph_transitions", "citation_adjacency",
                                "scope_and_uncertainty"))):
                raise ManuscriptError("Proofreading requires explicit full-read, transition, citation and scope checks")
            limitations = review.get("known_limitations", [])
            if not isinstance(limitations, list) or any(not isinstance(x, str) for x in limitations):
                raise ManuscriptError("Known limitations must be an array of strings")
            record = {
                "schema": "research-proofreading-v1",
                "manuscript_version": registered["version"],
                "manuscript_sha256": registered["sha256"],
                "reviewer_type": reviewer_type,
                "reviewer": review["reviewer"].strip()[:200],
                "checked": {key: True for key in
                            ("full_article_read", "paragraph_transitions", "citation_adjacency",
                             "scope_and_uncertainty")},
                "known_limitations": [item[:800] for item in limitations][:50],
                "notes": review["notes"].strip()[:8000],
                "review_source_sha256": sha256(review_raw),
            }
            payload = json_bytes(record)
            target = self._managed_path(f"proofreading/v{registered['version']:04d}.json")
            if target.exists():
                if target.read_bytes() == payload:
                    return {"saved": True, "idempotent": True, "path": str(target), **record}
                raise ManuscriptError("A different proofreading receipt already exists for this version")
            self._exclusive_write(target, payload)
            return {"saved": True, "idempotent": False, "path": str(target), **record}

    def check(self):
        result = self.status()
        if result["latest_result"] is None:
            result["errors"].append("No actual assembled article")
            result["mechanical_pass"] = False
        if not result["proofreading"]["available"]:
            result["errors"].append("Latest article has no bound complete-proofreading receipt")
            result["mechanical_pass"] = False
        return result


def main(argv=None):
    # Windows redirected stdout otherwise uses its legacy locale code page.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, help="Dedicated managed manuscript directory")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--question", required=True)
    init.add_argument("--title", required=True)
    init.add_argument("--ledger", required=True)
    init.add_argument("--language", default="zh")
    init.add_argument("--style", default="researched_article")
    init.add_argument("--mode", choices=("deep", "brief"))
    init.add_argument("--outline")
    init.add_argument("--target-length", type=int)
    init.add_argument("--min-length", type=int)
    init.add_argument("--length-metric", choices=sorted(METRICS))
    commit = sub.add_parser("commit")
    commit.add_argument("section")
    commit.add_argument("--file", required=True)
    commit.add_argument("--source-ids", nargs="*", default=[])
    commit.add_argument("--claim-ids", nargs="*", default=[])
    revise = sub.add_parser("revise", help="Commit a new chapter version on an existing plan and optionally assemble a new draft version")
    revise.add_argument("section")
    revise.add_argument("--file", required=True)
    revise.add_argument("--source-ids", nargs="*", default=[])
    revise.add_argument("--claim-ids", nargs="*", default=[])
    revise.add_argument("--assemble", action="store_true")
    revise.add_argument("--partial-reason")
    assemble = sub.add_parser("assemble")
    assemble.add_argument("--partial-reason")
    proofread = sub.add_parser("proofread")
    proofread.add_argument("--review-file", required=True)
    sub.add_parser("status")
    sub.add_parser("check")
    args = parser.parse_args(argv)
    manuscript = Manuscript(args.dir)
    try:
        if args.command == "init":
            outline = json.loads(Path(args.outline).read_text(encoding="utf-8-sig")) if args.outline else None
            result = manuscript.init(args.question, args.title, args.ledger, args.language, args.style, args.mode,
                                     outline, args.target_length, args.min_length, args.length_metric)
        elif args.command == "commit":
            result = manuscript.commit(args.section, args.file, args.source_ids, args.claim_ids)
        elif args.command == "revise":
            # Never re-initialise or delete a plan: revisions append a chapter version
            # and (optionally) an assembly version, preserving every prior snapshot.
            manuscript._load()
            commit_result = manuscript.commit(args.section, args.file, args.source_ids, args.claim_ids)
            if args.assemble:
                result = {"revise": commit_result, "assemble": manuscript.assemble(args.partial_reason)}
            else:
                result = {"revise": commit_result}
        elif args.command == "assemble":
            result = manuscript.assemble(args.partial_reason)
        elif args.command == "proofread":
            result = manuscript.proofread(args.review_file)
        else:
            result = getattr(manuscript, args.command)()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if result.get("mechanical_pass") is False else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError) as exc:
        print(json.dumps({"mechanical_pass": False, "error": str(exc), "quality_status": "not_semantically_validated"}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
