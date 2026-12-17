"""Extractive tailoring. Move source text, never invent claims or merge employers."""

import re


def focus_sections(parts, weights, positive):
    if not weights:
        return parts

    def value(text):
        found = positive(text, weights)
        return sum(weights[k] for k in sorted(found) if k in weights)

    # Use the original lead sentence for context. Select the strongest supporting
    # sentence only if it actually mentions a role requirement.
    result = []
    strength = {}
    for name, kind, body in parts:
        if kind == "summary":
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", " ".join(body))
            if len(sentences) > 2 and all(len(s) > 22 for s in sentences):
                high = max(range(1, len(sentences)), key=lambda i: value(sentences[i]))
                if value(sentences[high]):
                    body = [" ".join((sentences[0], sentences[high]))]
        strength[kind] = value("\n".join(body))
        result.append((name, kind, body))

    # Keep the applicant's education/experience order. A stronger project
    # can be surfaced sooner without changing the order of employers.
    def priority(part):
        kind = part[1]
        if kind == "summary":
            return 0
        if kind == "skills":
            return 1
        if kind == "projects" and strength[kind] > strength.get("experience", 0):
            return 2
        return 3

    return sorted(result, key=priority)


def focus_examples(groups, terms, weights, trim):
    """Keep valuable examples and a minimum of context for each original role."""
    for g in groups:
        if g["kind"] not in ("experience", "projects") or len(g["bullets"]) < 3:
            continue
        remaining = g["bullets"].copy()
        chosen = []
        covered = set()
        while remaining:
            if not trim and len(chosen) >= 3:
                chosen.extend(remaining)
                break

            def benefit(line):
                keys = terms(line)
                return (
                    sum(weights[k] for k in sorted(keys - covered)),
                    sum(weights[k] for k in sorted(keys)),
                )

            line = max(remaining, key=benefit)
            if trim and len(chosen) >= 2 and not terms(line):
                break
            if trim and len(chosen) >= 4 and not (terms(line) - covered):
                break
            remaining.remove(line)
            chosen.append(line)
            covered.update(terms(line))
        g["bullets"] = chosen
