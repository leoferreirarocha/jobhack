"""Run from the repository root. Write only fictional data to an external directory.

python tests/benchmark.py /path/outside/the/repository
Requires full Git history and the same local PDF dependencies as the app.
"""

import csv
from dataclasses import asdict
from difflib import SequenceMatcher
import io
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile

from sector_cases import cases, run, Case

ROOT = Path(__file__).resolve().parents[1]
CONTROL = "Python Java JavaScript SQL Excel Git Docker Linux AWS Azure React Vue PHP HTML CSS Rust Spring PostgreSQL"


def inputs():
    yield from cases()
    yield Case(
        "control",
        "Tools",
        CONTROL,
        "Alex Demo\ndemo@example.org\nExperience\nSupport | Demo | 2020 - 2025\n- Answered customer questions.\nSkills\n"
        + CONTROL,
        [],
        "",
        "en",
    )


def historic(version, destination):
    # Python executes from a clean temporary directory so that imports
    # cannot accidentally resolve to the current engine.
    results = {}
    for c in inputs():
        if version == "v1":
            from jobpilot import documents, matching as m

            common = sorted(
                m.skills(m.fold(c.resume)) & m.skills(m.fold(c.title + " " + c.job))
            )[:25]
            results[c.key] = dict(text=documents.draft(c.resume, c.title, common))
        else:
            draft, _ = run(c)
            a = draft["analysis"]
            results[c.key] = dict(
                text=draft["text"],
                before=a["before"],
                after=a["after"]["score"],
                version=a["version"],
            )
    destination.write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def previous(commit, version, out):
    with tempfile.TemporaryDirectory() as folder:
        payload = subprocess.check_output(
            ["git", "archive", "--format=zip", commit, "jobpilot"], cwd=ROOT
        )
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            archive.extractall(folder)
        path = out / (version + ".json")
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                "import sys;sys.path[:0]=sys.argv[1:3];import benchmark;benchmark.historic(sys.argv[3],benchmark.Path(sys.argv[4]))",
                folder,
                str(ROOT / "tests"),
                version,
                str(path),
            ],
            check=True,
            cwd=folder,
        )
        return json.loads(path.read_text(encoding="utf-8"))


def bullets(text):
    return {line for line in text.splitlines() if line.startswith("- ")}


def similarity(left, right):
    return round(
        100 * SequenceMatcher(None, left.split(), right.split(), autojunk=False).ratio()
    )


def main(out):
    if out.is_relative_to(ROOT):
        raise ValueError("Use an output folder outside the project.")
    out.mkdir(exist_ok=True, parents=True)
    v1 = previous("9bf5012", "v1", out)
    v16 = previous("e01bb7e", "v16", out)
    sys.path.insert(0, str(ROOT))
    from jobpilot import affinity, onepage
    from pypdf import PdfReader

    rows = []
    for c in inputs():
        begin = time.perf_counter()
        d, pdf = run(c)
        elapsed = round(1000 * (time.perf_counter() - begin))
        repeat, second = run(c)
        assert d["text"] == repeat["text"] and pdf == second
        a = d["analysis"]
        target = out / c.key
        target.mkdir(exist_ok=True)

        def score(body):
            return affinity.inspect(body, a["market"], a["extra"], c.title)["score"]

        def write(name, body, raw):
            doc = PdfReader(io.BytesIO(raw))
            assert len(doc.pages) == 1
            assert onepage.compact(doc.pages[0].extract_text()) == onepage.compact(body)
            (target / (name + ".pdf")).write_bytes(raw)
            (target / (name + ".txt")).write_text(body, encoding="utf-8")

        write("source", c.resume, onepage.export_pdf(c.resume))
        write("tailored", d["text"], pdf)
        (target / "data.json").write_text(
            json.dumps(
                dict(inputs=asdict(c), analysis=a), indent=2, ensure_ascii=False
            ),
            encoding="utf-8",
        )
        old = v16[c.key]
        orig = score(c.resume)
        current = score(d["text"])
        assert (
            orig == a["before"] and current == a["after"]["score"] and current >= orig
        )
        for key, record in [("jobpilot", v1[c.key]), ("v016", old)]:
            (target / (key + ".txt")).write_text(record["text"], encoding="utf-8")
        protected = [
            line for line in c.resume.splitlines() if "@" in line or " | " in line
        ] + [c.resume.splitlines()[0]]
        words = d["text"].split()
        rows.append(
            dict(
                case=c.key,
                base=orig,
                pilot=score(v1[c.key]["text"]),
                old=score(old["text"]),
                now=current,
                gain=current - orig,
                native_before=old["before"],
                native_after=old["after"],
                selected016=old["version"],
                matched=a["after"]["count"],
                required=a["after"]["total"],
                proof=sum(x["proof"] for x in a["after"]["reasons"]),
                missing=sum(x not in d["text"] for x in protected),
                missing016=sum(x not in old["text"] for x in protected),
                new_bullets=len(bullets(d["text"]) - bullets(c.resume)),
                rewrites=a["trace"]["rewritten"],
                similarity=similarity(c.resume, d["text"]),
                words=len(words),
                ms=elapsed,
                repair=a["trace"].get("repair", ""),
                verified=True,
            )
        )
    with (out / "metrics.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    for group in [rows[:20], rows[0:20:2], rows[1:20:2]]:
        print(
            len(group),
            {
                k: round(statistics.mean(r[k] for r in group), 2)
                for k in (
                    "base",
                    "pilot",
                    "old",
                    "now",
                    "gain",
                    "rewrites",
                    "similarity",
                    "missing",
                    "missing016",
                    "ms",
                )
            },
        )
    print(rows[-1])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
