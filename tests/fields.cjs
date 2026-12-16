// Validate and exercise each real catalog in both interface languages.
const assert = require("node:assert/strict"),
  fs = require("node:fs"),
  vm = require("node:vm");
const scripts = [
  ...fs
    .readFileSync("public/index.html", "utf8")
    .matchAll(/src="\/([\w-]+)\.js"/g),
]
  .map((x) => x[1])
  .filter((x) =>
    /^(professions|fields-|paths|drills|boss|specialties|practice)/.test(x),
  )
  .map((x) => fs.readFileSync("public/" + x + ".js", "utf8"))
  .join("\n");
for (const locale of [0, 1]) {
  const api = {
    L: (...args) => args[locale],
    state: { roster: { profiles: {}, active: "", attempts: {} } },
  };
  vm.runInNewContext(
    scripts +
      "\nthis.logic={professions,careerContent,pathRounds,caseRow,rankPaths,skillDrills}",
    api,
  );
  const {
    professions,
    careerContent,
    pathRounds,
    caseRow,
    rankPaths,
    skillDrills,
  } = api.logic;
  const registry = professions(),
    keys = Object.keys(registry);
  assert(keys.length >= 16);
  for (const [id, p] of careerContent) {
    assert(p.units.length === 3 && p.name[locale]);
    for (const unit of p.units)
      for (const row of Object.values(unit))
        assert(row.length === 2 && row[locale].trim().length > 0, id);
  }
  let questions = [];
  for (const id of keys) {
    const pack = registry[id];
    api.state.roster.active = id;
    for (let tier = 1; tier <= 4; tier++) {
      const match = pathRounds(tier, {
        company: "School",
        title: pack.roles.split(",")[0],
      });
      assert.equal(match.length, 3);
      for (const { q } of match) assert.equal(q.length, tier + 3);
      for (const variant of [0, 1])
        for (let i = 0; i < 3; i++) {
          const { q } = caseRow(pack, i, variant, tier);
          assert.equal(
            new Set(q.slice(1, -1)).size,
            tier + 1,
            id + " duplicate",
          );
          assert(q.every((x) => x && typeof x === "string"));
          if (tier === 2) questions.push(q);
        }
    }
  }
  for (const [role, id] of [
    ["teacher", "education"],
    ["Professora", "education"],
    ["Game designer", "games"],
    ["Advogado", "law"],
    ["Illustrator", "art"],
    ["Researcher", "science"],
    ["Software engineer", "code"],
  ])
    assert.equal(rankPaths(registry, role, "")[0].id, id);
  for (const name of ["logic", "reading", "office", "programming"]) {
    const cards = skillDrills(name);
    assert(cards.length >= 3);
    cards.forEach((row) => {
      assert(row[0] !== row[1]);
      assert.equal(new Set(row.slice(2, 5)).size, 3);
    });
  }
  for (const metric of [(s) => s.length, (s) => s.split(/\s+/).length]) {
    const lengths = questions.map((q) => q.slice(1, -1).map(metric));
    const cues = [Math.max, Math.min].map(
      (fn) =>
        lengths.reduce(
          (sum, a) =>
            sum +
            Number(fn(...a) === a[0]) / a.filter((x) => x === a[0]).length,
          0,
        ) / lengths.length,
    );
    console.log(
      locale ? "PT" : "EN",
      keys.length + " packs",
      questions.length + " prompts",
      "longest / shortest",
      cues.map((x) => x.toFixed(2)),
    );
    assert(cues.every((x) => x < 0.4));
  }
}
