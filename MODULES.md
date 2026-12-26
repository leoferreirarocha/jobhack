# Extending JobHack

## Pick the smallest module to change

| Change | Files and contracts |
| --- | --- |
| Application engine | `jobpilot/apply/` holds the profile, answer rules, queue, browser and portal adapters. Commands start with `apply` and live in `center.py`. Add a portal as a row in `adapters.py`, a question as a rule in `questions.py` plus an `on_*` method in `answers.py`. `public/center.js` and `public/setup.js` own the screens. `extension/engine.js` asks the paired desktop for answers and never submits. The contracts are listed in `AUTOMATION.pt-BR.md`. |
| Menu | `places()` in `public/app.js` lists the four places and the tabs of each one. `navBar()` in `public/arcade.js` draws both rows. A new screen is one tab in a place, never a fifth place. |
| Guided first use | `public/guide.js` owns the order and reuses the profile, rules and campaign forms of `public/setup.js` and `public/center.js`. Do not write a second version of those forms. |
| Pending list | `pending` in `jobpilot/apply/center.py` puts everything that waits for the candidate in one list by urgency. `pendingPanel` in `public/center.js` draws it. A new reason to wait needs a place in that order. |
| Answers by email | `jobpilot/inbox.py` reads the mailbox over IMAP in read-only mode, classifies the message and matches it to an application. Only a clear match changes a stage. Keep the sentences that produced a false match in `tests/test_watch.py`. |
| Portal check | `jobpilot/apply/health.py` chooses one job per portal and `Runner.examine` opens it without filling. States are `ok`, `changed`, `login`, `person`, `closed` and `unavailable`. |
| Daily summary | `jobpilot/daily.py` counts, writes the text and shows the Windows notification. `public/watch.js` owns the three panels of this group. |
| Installer and updates | `installer.iss` installs per user. `jobpilot/updates.py` reads the latest public release, verifies the size, the SHA-256 and the publisher, copies the database and starts the installer. `jobpilot/version.py` is the only version number. `tests/check_windows.py` installs, updates and removes on a clean Windows. |
| Link intake | `jobpilot/public_web.py` checks each HTTPS destination, pins the connection to a public address and bounds reads. `importer.py` produces jobs from public pages and feeds. `public/inbox.js` owns the progress cards outside the active editor. |
| Companion | `jobpilot/companion.py` limits extension actions to local scoring, importing and drafting. `extension/companion.js` and `public/companion.js` use a one-shot reply ID. `extension/worker.js` opens the panel from a keyboard gesture. `jobpilot/launcher.py` owns the optional Windows protocol. |
| Language and filenames | `jobpilot/languages.py` and `public/locale.js` map language codes to existing version IDs, with zero for the main resume. Language bases used in the optimizer must be authorized at plan save. |
| Activity | `signals.py` indexes applications, filters hiring contacts and compares occupations with interview history. `public/atlas.js` owns the company graph, filters and recommendations. `public/medals.js` owns the seasonal frame controls. |
| Search performance | `ranking_cache.py` keeps up to 4,096 sets of requirements in memory. Update the input signature if new fields start influencing job requirements. |
| Browser import | `extension/posting.js` is a self-contained extractor. Keep it serializable and return a plain draft. Extend the fixture in `tests/check_fill.py` before changing a selector. |
| Reading order and differences | `public/review.js` coordinates paging over the current sorted list and compares source and edited text in memory. `public/pulse.css` holds the related layouts. |
| Application history | `jobpilot/outcomes.py` records first known stages, role labels and resume numbers per job. `public/pulse.js` groups these records on demand. Outcomes stay in the local job database alongside tracking, outside character backups. |
| Monthly objectives | `jobpilot/seasons.py` counts milestones. `public/seasons.js` manages goals, unlocks, lights and transitions. Change both UI and server level gates when adding palettes. |
| Reading and motion | `public/brief.js` groups posting data and reuses existing actions. `public/scroll.js` tracks visible sections and releases observers when panels change. `public/reader.css` owns responsive controls, sticky offsets and motion preferences. |
| Browser integration | `extension/bridge.js` talks to a paired tab. `public/assistant.js` handles navigation and draft imports. Keep all authorization in the main app. Update the asset list in `build.ps1` when adding extension files. |
| Map art or paths | Edit `public/regions.js`. Each district has a stable ID, coordinates in percent, a color, career keys and an SVG landmark. New careers fall back to Crossroads. `public/expedition.js` draws the scene and connects stations to real tools. The 3D city lives separately in `world.js`. |
| Art direction | `public/station.css` owns the map, item slots, progress and evidence gauges. Preserve the SVG coordinates in reduced motion. Replace local images under `public/` at the same relative URL. Keep artwork and currentColor icons local. Avoid external fonts or trackers. |
| Daily route | Keep the four action IDs in `journey` aligned with the award rule in `jobpilot/progress.py`. Completing actions outside the map counts. Duplicate actions cannot grant the bonus twice on the same day. |
| Equipment | `public/equipment.js` edits confirmed entries. `jobpilot/workkit.py` owns career scoping, deduplication, relevance checks and source version selection. A plan gets its own copy. Never derive resume claims from XP or a job description. |
| Job requirements | `jobpilot/requirements.py` owns bilingual aliases, section boundaries, action patterns, alternative groups, and tool families. Extend families for transfer hints and aliases only for directly equivalent statements. Keep `classic_priorities` for past plans. |
| Professional profile | `jobpilot/knowledge.py` scopes declarations, selects compatible authored evidence and checks role identity and dates. `public/facts.js` owns profile entry, provenance, gain indicators and collection filtering. `jobpilot/vault.py` validates restored declarations. |
| Resume writing | `jobpilot/rewrite.py` handles sentence edits, highlights and complete source blocks. `onepage.py` still measures the actual output. The normal path is `adapt → draft → optimizer.manual → optimize → fit.generate → tailor → career.craft`. Retain reusable evidence outside the template and test each addition in both languages with a negative case. |
| Affinity | `jobpilot/affinity.py` indexes evidence, scores it and explains the four components. `searchlab.py` precomputes per-resume scores and passes a ranker to `matching.find`. Keep rounding consistent with `public/loadout.js`. Keep pre-optimization plans on the legacy calculation. |
| Optimization | `jobpilot/optimizer.py` selects sources, limits trials, freezes approvals and checks thresholds. `focus.py` adjusts the section order and trims examples. `public/optimizer.js` owns filters, recipes, the score breakdown and plan controls. The pilot must recheck the rendered document. Use the fictional cases in `tests/test_optimizer.py`. |
| Campaign and guidance | `jobpilot/campaign.py` defines ordered milestones and one-time rewards. `public/journey.js` renders the campaign, market gaps and contact timeline. Add bilingual action descriptions to `public/hints.js`. Shared styles live in `public/signal.css`. |
| Job-specific PDF | `jobpilot/fit.py` defines weights and returns matched source excerpts. `proof.py` contains the action and number patterns. `structure.py` parses sections, `onepage.py` chooses achievements and renders a single page. The score excludes the generated headline. Edit `public/studio-lab.js` to change the live explanation. |
| Pilot and outreach | `public/pilot.js` handles previews and local draft batches. `dispatch.js` handles the queue. `jobpilot/service.py` rechecks the approved snapshot in the delivery cycle. `delivery.py` retains the final eligibility rules. `public/network.js` builds company searches and editable messages. Keep address discovery and delivery separate. |
| Brazil | Add a public employer subdomain and display name to `GROUPS` in `jobpilot/brazil.py`. Add a label to `sectorName` for a new group. The catalog is generated automatically. The adapter reads the public index and then a selected posting, reusing unchanged details up to 12 hours on refresh. Changes to the public HTML may require updating `page`. Keep the portal flag and add an offline fixture. |
| Portable saves | `public/vault.js` owns export, preview and confirmation. `jobpilot/vault.py` exports only listed tables and keys. A schema change requires a migration and compatibility tests for prior saves. Use disposable databases only. |

The .jhs v1 format authenticates the magic number, random 16-byte salt and 12-byte nonce as associated data. Each save uses a new salt and nonce. The app derives a 32-byte key with [Argon2id](https://cryptography.io/en/latest/hazmat/primitives/key-derivation-functions/) using 64 MiB, three iterations and four lanes. It encrypts compressed JSON with [AES-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/). Decryption checks authentication before bounded decompression. Import validates data and stored PDF checksums, binds confirmation to the selected file and replaces character tables in a transaction. There is no password recovery. Treat backups as private even when encrypted. This mechanism does not encrypt the active SQLite database.

## Extending the document engine

- Add a bilingual surface-form row and a career pack in `jobpilot/occupations.py`. Reuse the canonical key from matching when possible. Put approximate substitutes only in `requirements.FAMILIES`. Never treat a title cue or suggested project as proof.
- Add scoped sentence transformations in `narrative.py`. Verify that dates, quantities, ownership, negations and proficiency survive. `knowledge.consolidate` brings in compatible material. `refinement.finish` measures and, when necessary, repairs the printable version.
- Use `removeDoc(id)` in any new document surface. Pass 0 only for the actual main resume. Never put it inside a button. `documents.js` confirms and invalidates the current view. Exercise both cancel and confirm in a disposable profile.
- Add an independent example in `tests/test_strategy.py` and follow [the comparison protocol](AUDIT.md).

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

For a personal track, use **Choose a career → Mix specialties** instead. Type the occupation and select any three units. This stores references in the local database. For playable material without editing the repository, use **Workbench → Challenge editor**. Three or more questions enable a custom duel.

## Boundaries

| Module | Responsibility |
| --- | --- |
| public/professions.js and fields-* | Bilingual registry, specialty content and role keywords |
| public/paths.js, paths.css | Career selector, tree, achievements and progress views |
| public/drills.js | Adaptive scheduling, optional logic, computer and code exercises |
| public/toolkit.js | Alerts, local collections, interview and portfolio tools |
| jobpilot/paths.py | Transactional character changes, achievement counters and activity |
| jobpilot/radar.py | Feed transitions and remote signals |
| jobpilot/toolkit.py | Record validation and opt-in loopback coaching |
| jobpilot/service.py | Local command routing, profile persistence and task lifecycle |
| jobpilot/discovery.py, matching.py | Explicit title equivalents and skill vocabulary |

Use the existing source adapter interface in `jobpilot/sources.py` to add a board. Return normalized listings with stable keys. Raise on failed or incomplete reads. Mark windowed sources as partial in `radar.py`. Test new, removed, stale and returned listings before including a source.

## Persistence and trust

A new character inherits the current search on the first selection if the titles are related. Later careers start from their role list and a subset of location and salary preferences. Switching restores the character's last search, equipped revision and appearance. The main resume, saved searches, contact book, projects, tracked jobs and automation plan remain shared on the PC. The personal workbench is local SQLite storage with no additional encryption. Career changes never grant permission to send anything.

Each new account milestone credits the active character once. Previous milestones retain their account XP. Named character branches and weekly notes can be completed independently. Earlier technical nodes are still accessible under the relevant advanced path. A field note is self-assessed. Its text is stored locally, outside the resume. The generic workspace does not generate a game character until someone chooses a career.

Alert history keeps the latest 3,000 transitions and shows the latest event per listing. An initial successful snapshot establishes a baseline. An item disappearing from an employer board is a possible closure. A preview disappearing is only a missing preview. Listings reposted under different identifiers look new.

The optional model adapter sends requests only to the fixed loopback endpoint on port 11434. It uses [Ollama's installed model list](https://docs.ollama.com/api/tags) and [generation API](https://docs.ollama.com/api/generate) without following redirects. Use the [local-only setting](https://docs.ollama.com/faq) and trusted locally installed models. No model is installed by JobHack. Treat the listing, generated response and imported files as untrusted text. No generated suggestion can change a resume or send mail.
