"""Verify the final, printable text against the same immutable input rubric."""

import re
from . import affinity, fit, narrative
from .matching import fold
from .onepage import export_pdf, lines_of, heading
from .structure import section_name, body_language


def attempts(raw, rendered, baseline, current):
    """Restore original context, not isolated keywords or invented bullets."""
    lost = {
        r["evidence"]
        for r, s in zip(baseline["reasons"], current["reasons"])
        if r["points"] > s["points"]
    }
    lines = lines_of(rendered)
    section = ""
    recovered = []
    for row in lines_of(raw)[1:]:
        section = heading(row) or section
        if (
            section in ("skills", "summary", "languages")
            and row in lost
            and row not in lines
        ):
            where = next(
                (i + 1 for i, r in enumerate(lines) if heading(r) == section), None
            )
            if where is None:
                lines.extend([section_name(section, body_language(lines, "en")), row])
            else:
                lines.insert(where, row)
            recovered.append(row)
    if recovered:
        yield "restore", "\n".join(lines)
    # Preserve full work blocks and dates if generation cut crucial context.
    lines = lines_of(raw)
    insert = next((i for i, r in enumerate(lines) if heading(r)), len(lines))
    additions = []
    for row in lines_of(rendered)[1:]:
        if heading(row):
            section = heading(row)
            continue
        if section == "skills" and row not in lines:
            additions.append(row)
    if additions:
        slot = next(
            (i + 1 for i, r in enumerate(lines) if heading(r) == "skills"), None
        )
        if slot is not None:
            keys = {
                fold(k.strip()) for row in lines[slot:] for k in re.split(r"[,|;]", row)
            }
            labels = [
                k for row in additions for k in row.split(" | ") if fold(k) not in keys
            ]
            if labels:
                yield (
                    "retain",
                    "\n".join(lines[:slot] + [" | ".join(labels)] + lines[slot:]),
                )
        else:
            yield (
                "retain",
                "\n".join(
                    lines[:insert]
                    + [section_name("skills", body_language(lines, "en"))]
                    + additions
                    + lines[insert:]
                ),
            )
    yield "original", raw
    # A long source can overflow. Retain role headers, dates and every
    # marked example together, dropping only unsupported bullet lines.
    proof = {r["evidence"] for r in baseline["reasons"] if r["points"]}
    reduced = []
    for line in lines:
        if not line.startswith("- ") or line[:450] in proof:
            reduced.append(line)
    if reduced != lines:
        yield "compact", "\n".join(reduced)


def finish(draft, raw, version, market, extra, target, style, trials):
    data = draft["analysis"]
    trace = data["trace"]
    before = affinity.inspect(raw, market, extra, target)
    current = data["after"]
    if (current["score"] or 0) < (before["score"] or 0):
        trace["lostInTrial"] = [
            b["skill"]
            for b, a in zip(before["reasons"], current["reasons"])
            if a["points"] < b["points"]
        ]
        for mode, text in attempts(raw, draft["text"], before, current):
            try:
                export_pdf(text, style, single_page=True)
            except ValueError:
                continue
            grade = affinity.inspect(text, market, extra, target)
            trials.append(
                dict(
                    version=version,
                    repair=mode,
                    score=grade["score"],
                    before=before["score"],
                    proof=sum(r["proof"] for r in grade["reasons"]),
                    deep=True,
                )
            )
            if grade["score"] >= before["score"]:
                draft.update(text=text, count=len(lines_of(raw)))
                data.update(after=grade, version=version)
                trace.update(repair=mode, rewritten=0, recovered=False)
                if mode in ("original", "compact"):
                    trace["imported"] = []
                    data["items"] = []
                break
        else:
            # Multi-page reference cannot be substituted for a one-page PDF.
            # Keep the measured result visible. Never send it automatically.
            trace["repair"] = "review"
    after = data["after"]
    trace["imported"] = [
        r
        for r in trace["imported"]
        if any(x["supported"] == r["skill"] for x in after["reasons"])
    ]
    data["items"] = [
        name for name in data["items"] if fold(name) in fold(draft["text"])
    ]
    data.update(
        reference=version,
        before=before["score"],
        initial=before["parts"],
        edits=fit.draft_changes(raw, draft["text"], before, after),
    )
    draft.update(
        matched=[r["supported"] for r in after["reasons"] if r["points"]],
        gaps=[r["skill"] for r in after["reasons"] if not r["points"]][:14],
        omitted=[s for s in lines_of(raw) if s not in draft["text"] and not heading(s)],
    )
    narrative.review(draft["text"], before, after, trace, extra)
    return draft
