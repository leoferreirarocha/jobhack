"""Skills-only posting flow, using a disposable profile."""

from io import BytesIO
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from pypdf import PdfReader

from jobpilot import affinity, knowledge, skill_tail, optimizer
from jobpilot.service import Service, DEFAULT_PLAN
from jobpilot.sources import listing
from jobpilot.matching import analyze
from jobpilot.onepage import compact

CV = """Alex Demo
alex@example.org
Resumo
Atuação em projetos digitais.
Habilidades
SQL
Experiência profissional
Analista | Demo | 2024 - 2025
- Analisei dados em SQL para 4 equipes.
Idiomas
Inglês B2"""
AD = "Requisitos obrigatórios\n**.NET**, Azure, API, JavaScript, React\nDiferenciais\nSwift\nBenefícios\nCurso de inglês"
FIVE = [".NET", "Azure", "API", "JavaScript", "React"]


ALL = [*FIVE, "Swift"]


class SkillsTest(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = Service(folder.name)
        self.call = self.s.action
        self.call("resume", dict(text=CV))
        self.job = self.add(AD, "1")

    def add(self, text, code):
        row = analyze(
            listing(
                "lever:sample",
                "Demo",
                "Java Developer",
                "Brazil",
                text,
                "https://example.org/" + code,
                "Remoto",
            )
        )
        with self.s.connection() as db:
            self.s.save_jobs(db, [row])
        return row["id"]

    def draft(self, job=None, version=0):
        return self.call(
            "draft",
            dict(id=job or self.job, skillsOnly=True, sourceNum=version, editor=True),
        )

    def test_full_tail_in_pdf_without_changing_history_or_profile(self):
        with patch("socket.socket.connect", side_effect=AssertionError("offline")):
            d = self.draft()
        text = d["text"]
        self.assertEqual(
            text,
            CV.replace("\nHabilidades\nSQL", "")
            + "\nHabilidades\nSQL | "
            + " | ".join(ALL),
        )
        self.assertEqual(ALL, d["reviewSkills"])
        self.assertEqual(ALL, d["autoSkills"])
        self.assertEqual(CV, self.s.state()["resume"])
        self.assertGreater(d["analysis"]["after"]["score"], 0)
        self.assertEqual(self.call("version", dict(num=d["version"]))["body"], text)
        doc = PdfReader(BytesIO(self.call("archivePdf", dict(num=d["version"]))))
        self.assertEqual(1, len(doc.pages))
        self.assertEqual(compact(text), compact(doc.pages[0].extract_text()))
        with self.s.connection() as db:
            facts = optimizer.library(self.s, db)[d["version"]]
        self.assertFalse(set(FIVE) & knowledge.collect(facts, []).keys())
        self.assertFalse(set(FIVE) & affinity.index(facts).keys())

    def test_repeat_switch_and_editable_copy(self):
        d = self.draft()
        clone = self.draft(version=d["version"])
        self.assertEqual(d["text"], clone["text"])
        self.assertEqual(d["version"], clone["version"])
        saved = self.call(
            "saveVersion",
            dict(
                id=self.job,
                autoSkills=d["autoSkills"],
                text=d["text"] + " | Docker",
            ),
        )
        another = self.draft(
            self.add("Required skills\nC++, C#, Python", "2"), saved["num"]
        )
        self.assertIn("SQL | Docker", another["text"])
        self.assertEqual(another["reviewSkills"], ["C++", "C#", "Python"])
        self.assertNotIn("Azure", another["text"])
        rewrite = self.call("draft", dict(id=self.job, sourceNum=saved["num"]))
        for term in ALL:
            self.assertIn(term, rewrite["text"])

    def test_ledger_needs_no_employer_example_and_keeps_level(self):
        self.call("expertise", dict(skills=["Azure", "React", "JavaScript básico"]))
        text = self.draft()["text"]
        self.assertTrue(
            text.endswith(
                "SQL | .NET | Azure | API | JavaScript básico | React | Swift"
            )
        )
        self.assertNotIn("React", text.split("Habilidades")[0])

    def test_headings_optional_sections_aliases_and_no_cap(self):
        self.assertEqual(ALL, skill_tail.extract(AD))
        self.assertEqual(
            FIVE + ["Ruby"],
            skill_tail.extract(
                "Required skills: .NET, Azure, APIs, JS, React.js, React, JavaScript. Preferred: Ruby"
            ),
        )
        tools = "Git C++ Python Node.js TypeScript Docker Kubernetes Redis SQL PostgreSQL AWS Selenium Go Swift React JavaScript .NET C#"
        keys = skill_tail.extract(tools)
        self.assertEqual(len(keys), 18)
        raw = "Sample Name\nsample@example.org\nSkills: Docker\nExperience\n- Helped in class.\nTechnical skills\nSQL\nEducation\nBA | Demo"
        d = skill_tail.compose(raw, keys, [], [], "en")[0]
        self.assertEqual(1, d.count("Skills"))
        self.assertEqual(1, d.count("Docker"))
        self.assertIn("C#", d)
        self.assertIn("C#", skill_tail.compose(raw, keys, [], [], "en")[2])
        self.assertIn("Education\nBA | Demo\nSkills", d)
        self.assertNotIn("Role focus", d)
        self.assertEqual(
            "Example\nSkills\nReact",
            skill_tail.compose("Example", ["React"], ["React"], [], "en")[0],
        )

    def test_explicit_lists_keep_unfamiliar_tools_and_exclude_other_sections(self):
        self.assertEqual(
            [
                ".NET",
                "Azure DevOps",
                "API",
                "JavaScript",
                "React",
                "F#",
                "SolidJS",
                "Atlassian Cloud",
                "Python",
            ],
            skill_tail.extract(
                "Sobre nós: usamos Java. Requisitos: .NET, Azure DevOps, API, JS e React, "
                "F#, SolidJS, Atlassian Cloud. Diferenciais: Python. Benefícios: aulas de inglês."
            ),
        )
        self.assertEqual(
            ["Deno", "RxJS", "Fastify", "Svelte", "PHP"],
            skill_tail.extract(
                "<h3>Required skills:</h3><li>Deno, RxJS</li><li>Fastify and Svelte</li>Preferred skills: PHP"
            ),
        )
        text = skill_tail.compose(
            "Sample\nSkills\nFastify", ["Fastify", "Deno"], ["Deno"], ["Deno"], "en"
        )[0]
        self.assertEqual("Sample\nSkills\nFastify | Deno", text)

    def test_overflow_preserves_every_term_and_returns_editor(self):
        self.call(
            "resume",
            dict(text=CV + "\n" + "\n".join("Another long line." for _ in range(80))),
        )
        result = self.draft()
        self.assertGreater(result["version"], 0)
        self.assertEqual(80, result["text"].count("Another long line."))
        self.assertEqual(result["reviewSkills"], ALL)
        pdf = self.call("archivePdf", dict(num=result["version"]))
        pages = PdfReader(BytesIO(pdf)).pages
        self.assertGreater(len(pages), 1)
        self.assertEqual(len(pages), result["pageCount"])
        self.assertEqual(
            compact(result["text"]), compact("".join(p.extract_text() for p in pages))
        )

    def test_opted_in_plan_uses_frozen_facts_and_holds_unsupported_job(self):
        self.call("expertise", dict(skills=["Azure"]))
        self.call(
            "plan",
            DEFAULT_PLAN
            | dict(
                optimizer=True,
                minimumBase=0,
                goal=90,
                strategy="skills",
                approvedIds=[],
            ),
        )
        self.call("expertise", dict(skills=["React"]))
        out = self.call("preview", dict(id=self.job))
        self.assertIn("SQL | .NET | Azure", out["text"])
        self.assertIn("React", out["text"])
        self.assertNotIn("Azure", out["autoSkills"])
        self.assertIn("React", out["reviewSkills"])
        self.assertTrue(out["screening"])
        self.assertFalse(self.s.state()["plan"]["send"])

    def test_legacy_copy_upgrades_without_replacing_archived_pdf(self):
        first = "Demo\nHabilidades\nSQL\nFoco da vaga · .NET | Azure"
        num = self.call("saveVersion", dict(id=self.job, text=first))["num"]
        before = self.call("archivePdf", dict(num=num))
        editable = self.call("version", dict(num=num, editCopy=True))
        self.assertEqual(editable["body"], "Demo\nHabilidades\nSQL | .NET | Azure")
        self.assertEqual(editable["autoSkills"], [".NET", "Azure"])
        self.assertEqual(self.call("version", dict(num=num))["body"], first)
        self.assertEqual(self.call("archivePdf", dict(num=num)), before)

    def test_bilingual_context_and_delivery_boundary(self):
        description = """What we're looking for
C++ and Unreal Engine development experience
General experience with web services
UMG and Slate experience is a plus
Strong analytical and problem-solving skills
Nice to have: Blender, Houdini
Benefits: free English classes and gym"""
        keys = skill_tail.extract(description)
        self.assertEqual(
            keys,
            [
                "C++",
                "Unreal Engine",
                "Web services",
                "UMG",
                "Slate",
                "Analytical thinking",
                "Resolução de problemas",
                "Blender",
                "Houdini",
            ],
        )
        self.assertEqual(
            skill_tail.extract(
                "Diferenciais: UMG e Slate. Benefícios: curso de francês."
            ),
            ["UMG", "Slate"],
        )
        self.assertEqual(
            skill_tail.extract(
                "Requirements: .NET, C++, C#, Node.js, TypeScript. SQL is not required."
            ),
            [".NET", "C++", "C#", "Node.js", "TypeScript"],
        )
        many = skill_tail.extract(
            "Skills: " + ", ".join("Widget" + str(i) for i in range(25))
        )
        self.assertEqual(len(many), 25)
        for profile in [many, []]:
            body, added, review = skill_tail.compose(CV, many, profile, [], "pt")
            self.assertEqual(added, many)
            self.assertEqual(review, [] if profile else many)
            self.assertNotIn("Widget", body.split("Habilidades")[0])
            self.assertEqual(skill_tail.compose(body, many, profile, [], "pt")[1], [])

    def test_saved_pdf_score_is_specific_to_one_posting(self):
        d = self.draft()
        second = self.add(AD, "different")
        data = self.call(
            "search",
            dict(
                profile={"affinityMode": "equipped", "signals": True},
                version=d["version"],
            ),
        )
        scores = {j["id"]: j["score"] for j in data["items"]}
        self.assertEqual(scores[self.job], d["analysis"]["after"]["score"])
        self.assertEqual(scores[second], d["analysis"]["before"])
        self.assertGreater(scores[self.job], scores[second])
        self.assertEqual(
            d["analysis"]["after"],
            self.call("evaluate", d["analysis"] | dict(text=d["text"])),
        )

    def test_tools_in_responsibilities(self):
        job = self.add(
            "Build immersive simulations and XR experiences using C# scripting in Unity. Optimize asset pipelines and resolve technical bottlenecks. Benefits: English classes.",
            "immersive",
        )
        d = self.draft(job)
        for term in (
            "XR",
            "simulações",
            "C#",
            "Scripting",
            "Unity",
            "Pipelines de assets",
            "Otimização de desempenho",
        ):
            self.assertIn(term, d["text"].split("Habilidades")[-1])

    def test_prior_release_and_list_formats(self):
        for original, expected in [
            ("SQL, Python", "SQL, Python, .NET, Azure, API, JavaScript, React"),
            ("SQL; Python", "SQL; Python; .NET; Azure; API; JavaScript; React"),
            ("- SQL", "- SQL\n- .NET\n- Azure\n- API\n- JavaScript\n- React"),
            (
                "SQL\nFoco da vaga · Scala",
                "SQL | .NET | Azure | API | JavaScript | React",
            ),
            (
                "SQL\nRole focus · Scala",
                "SQL | .NET | Azure | API | JavaScript | React",
            ),
        ]:
            with self.subTest(original=original):
                source = "Demo\nSkills\n" + original
                v = skill_tail.compose(source, FIVE, FIVE, [], "en")
                self.assertEqual("Demo\nSkills\n" + expected, v[0])
                self.assertEqual(
                    "Demo\nSkills\n" + original.split("\n")[0],
                    skill_tail.evidence_text(v[0], FIVE),
                )
