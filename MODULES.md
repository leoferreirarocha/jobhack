# Extending JobHack

## Add a career without editing the scoring engine

A career is a bilingual pack registered in one of the `public/fields-*.js` files. Copy a block such as `education`, change its permanent lowercase ID and author three units. To use a separate file, load it after `professions.js` and before `paths.js` in `public/index.html`. Include the file name in the form `fields-name.js` so the catalog test discovers it automatically. All public assets are bundled by the Windows build.

| Field | Purpose |
| --- | --- |
| name | English and Portuguese display labels, in that order |
| roles | Comma-separated search titles in both languages |
| hints | Related terms used for local suggestions |
| units | Three specialties, each identified by its original position |
| title | Short name for the branch |
| caseA, caseB | Distinct situations involving the same decision |
| answer, b, c | Best next action and two believable mistakes for case A |
| why, d, e | Best reasoning and two misleading interpretations for case B |

Write every unit field as an English and Portuguese pair. Each option must have a distinct meaning. Cross-check difficult tiers because they also offer actions or explanations from neighboring units. Use fictional cases. Leave personally identifiable or confidential material out of contributions. Avoid changing stable IDs or reordering shipped units without a migration. Run `node tests/fields.cjs` and `node tests/questions.cjs` from the repository root.

For a personal track, use **Choose a career → Mix specialties** instead. Type the occupation and select any three units. This stores references in the local database. For playable material without editing the repository, use **Workbench → Challenge editor**. Three or more questions enable a custom duel. Exported packs are data only. Importing a file links its questions to the current career. Check all text and URLs before sharing.

## Boundaries

| Module | Responsibility |
| --- | --- |
| public/professions.js and fields-* | Bilingual registry, specialty content and role keywords |
| public/paths.js, paths.css | Career selector, tree, achievements and progress views |
| public/drills.js | Adaptive scheduling, optional logic, computer and code exercises |
| public/toolkit.js | Alerts, local collections, interview and portfolio tools |
| jobpilot/paths.py | Transactional character changes, achievement counters and activity |
| jobpilot/radar.py | Feed transitions and remote or freelance signals |
| jobpilot/toolkit.py | Record validation, local pack exchange and opt-in loopback coaching |
| jobpilot/service.py | Local command routing, profile persistence and task lifecycle |
| jobpilot/discovery.py, matching.py | Explicit title equivalents and skill vocabulary |

Use the existing source adapter interface in `jobpilot/sources.py` to add a board. Return normalized listings with stable keys. Raise on failed or incomplete reads. Mark windowed sources as partial in `radar.py`. Test new, removed, stale and returned listings before including a source.

## Persistence and trust

A new character inherits the current search on the first selection if the titles are related. Later careers start from their role list and a subset of location and salary preferences. Switching restores the character's last search, equipped revision and appearance. The main resume, saved searches, contact book, projects, tracked jobs and automation plan remain shared on the PC. The personal workbench is local SQLite storage with no additional encryption. Career changes never grant permission to send anything.

Each new account milestone credits the active character once. Previous milestones retain their account XP. Named character branches and weekly notes can be completed independently. Earlier technical nodes are still accessible under the relevant advanced path. A field note is self-assessed. Its text is stored locally, outside the resume. The generic workspace does not generate a game character until someone chooses a career.

Alert history keeps the latest 3,000 transitions and shows the latest event per listing. An initial successful snapshot establishes a baseline. An item disappearing from an employer board is a possible closure. A preview disappearing is only a missing preview. Listings reposted under different identifiers look new.

The optional model adapter sends requests only to the fixed loopback endpoint on port 11434. It uses [Ollama's installed model list](https://docs.ollama.com/api/tags) and [generation API](https://docs.ollama.com/api/generate) without following redirects. Use the [local-only setting](https://docs.ollama.com/faq) and trusted locally installed models. No model is installed by JobHack. Treat the listing, generated response and imported files as untrusted text. No generated suggestion can change a resume or send mail.

The freelance exchange works between people who exchange JSON packs. It also filters connected sources. There is no hosted exchange, payment processor, employer verification or moderation service.
