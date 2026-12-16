// Profession definitions are plain bilingual content. Keys and unit order persist in local saves.
const careerContent = new Map();
function registerProfession(id, pack) {
  if (!/^[a-z]+$/.test(id) || careerContent.has(id) || pack.units.length !== 3)
    throw Error("Invalid career pack: " + id);
  careerContent.set(id, pack);
}
function professions() {
  const registry = Object.create(null);
  for (const [id, { name, roles, hints, units }] of careerContent) {
    registry[id] = {
      id,
      name: L(...name),
      roles,
      hints,
      units: units.map((u) => ({
        title: L(...u.title),
        prompts: [L(...u.caseA), L(...u.caseB)],
        answer: L(...u.answer),
        wrong: [L(...u.b), L(...u.c)],
        why: L(...u.why),
        fallacies: [L(...u.d), L(...u.e)],
      })),
    };
  }
  return registry;
}
