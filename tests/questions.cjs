// Audit the actual UI bank in both languages. Ties count as a random choice among tied answers.
const assert = require("node:assert/strict"),
  fs = require("node:fs"),
  vm = require("node:vm");
const scripts = ["practice", "specialties", "boss"]
  .map((name) => fs.readFileSync("public/" + name + ".js", "utf8"))
  .join("\n");
for (const locale of [0, 1]) {
  const api = { L: (...words) => words[locale] };
  vm.runInNewContext(
    scripts +
      "\nthis.bank={rounds,interview,branchData,leadCase,expertCase,engineCases}",
    api,
  );
  const { rounds, interview, branchData, leadCase, expertCase, engineCases } =
    api.bank;
  const skills = branchData(),
    keys = Object.keys(skills);
  const questions = [
    ...rounds(),
    ...Object.values(skills).flatMap((v) => v[2].map((q) => q.slice(1))),
    ...[1, 2, 3, 4].flatMap((t) => interview(t, null)),
    ...keys.map(leadCase),
    ...keys.map(expertCase),
    ...Object.values(engineCases()).flat(),
  ];
  assert.equal(questions.length, 49);
  for (const title of [
    "QA Analyst",
    "Game Designer",
    "Godot Developer",
    "Unity Programmer",
    "Desenvolvedor Godot",
    "Support Specialist",
    "Software Engineer",
    "Data Analyst",
    "Generalist",
  ]) {
    const questions = new Set();
    for (let tier = 1; tier <= 4; tier++) {
      const match = interview(tier, { title, company: "Studio" });
      assert.equal(match.length, 3);
      for (const q of match) {
        assert.equal(q.length, tier + 3);
        assert.equal(new Set(q.slice(1, -1)).size, tier + 1);
        questions.add(q[0]);
      }
    }
    assert.equal(questions.size, 12);
  }
  for (const [label, len] of [
    ["chars", (s) => s.length],
    ["words", (s) => s.split(/\s+/).length],
  ]) {
    const rows = questions.map((q) => q.slice(1, -1).map(len));
    const chance = rows.reduce((n, r) => n + 1 / r.length, 0);
    let longest = 0,
      shortest = 0,
      unique = 0;
    for (const a of rows) {
      const hits = (fn) =>
        a[0] === fn(...a) ? 1 / a.filter((x) => x === a[0]).length : 0;
      longest += hits(Math.max);
      shortest += hits(Math.min);
      if (hits(Math.max) === 1) unique++;
      if (label === "chars")
        assert.ok(Math.min(...a) / Math.max(...a) > 0.68, JSON.stringify(a));
    }
    console.log(locale ? "PT" : "EN", label, {
      unique,
      of: rows.length,
      longest,
      shortest,
      chance,
    });
    assert.ok(Math.max(longest, shortest) <= chance + 3);
    for (const count of [2, 3, 4, 5]) {
      const group = rows.filter((a) => a.length === count);
      for (const fn of [Math.max, Math.min]) {
        const wins = group.filter(
          (a) => fn(...a) === a[0] && a.filter((x) => x === a[0]).length === 1,
        ).length;
        assert.ok(wins <= Math.ceil(group.length / count) + 2);
      }
    }
  }
}
