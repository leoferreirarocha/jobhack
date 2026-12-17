# JobHack roadmap

## 0.17 beta

The [audit](AUDIT.md) includes ten occupational families, score distributions and an offline comparison runner. Rewriting now starts from the source shown on the listing. Contextual document removal reaches the editor, history, search, equipment and delivery views.

One-click rewriting, profile skills, single-version removal and localhost access are now available alongside the optimizer, affinity filters, approved per-job resume selection, campaign, market gaps and contact history. See [Modules](MODULES.md) for the extension points.

Next priorities for a solo maintainer

1. Collect independent, consented examples for blind review and track gains separately from omissions. Test one-page readability, dates, omissions, skill-level qualifiers and unsupported claims with every release.
2. Measure unique open roles by sector and state. Test the public employer adapters against layout changes. Add explicit reasons for remote eligibility and measure scoring speed on larger collections.
3. Add more scenarios per skill, schedule delayed reviews and test whether practice transfers to a new task. Ask practitioners in each field to review ambiguous choices.
4. Offer an optional digest of changes and follow-ups, scoped per character. Add more languages through separate content packs.
5. Keep contribution exchange file-based until a hosted service can support abuse reporting, verification, account deletion and moderation.

## Earlier plans

**Success means more relevant conversations and interviews for the time a person spends searching.** These are proposals for a solo developer. Only features described in the [user guide](README.md) are shipped. Keep the core local, free and usable offline with previously downloaded listings. Start with one problem at a time.

**0.12 beta update** · Game job search now has dedicated employer and feed sources. Practice includes engine-specific cases. The bilingual answer-length audit runs locally with Node.

### Next experiments for game job seekers

1. **Useful alerts first.** Compare new, changed and reopened listings with the last check. Test a weekly digest grouped by engine, with explicit Brazil eligibility and manual review for uncertain regions.
2. **Portfolio evidence.** Let candidates link a playable build, a short gameplay clip, code and a written explanation of their role. Suggest the most relevant two examples for each posting and require approval before including them.
3. **Practice that adapts.** Keep a private record of missed topics, revisit them with different examples and explain what would make each distractor correct. Include Unity, Godot and Unreal debugging cases before adding more general questions.
4. **Source reliability.** Rank candidate sources by recent unique roles and the number of expired or duplicated listings. Prioritize Brazilian indie studios with an official, stable feed. Add a source-specific report button with no automatic sharing of profile data.

**0.11 beta update** · The resume collection, comparison by posting, browser form assistant, skill paths, city growth, weekly exercises and four interview levels are available. For the next training updates, start with short digital literacy and logic duels for public service exams. Include original questions and an explanation for each answer. Later, add code tracing and debugging puzzles using fixed examples and expected results. Keep practice achievements separate from professional credentials.

**0.10 beta update** · Items 02 and 03 are now available for new job-specific documents. The editor detects page overflow. Identifying the exact paragraph that triggered it is still on the roadmap. Item 29 now includes accessories and daily missions. Backup and restore remain the highest-priority reliability improvement.

## How to choose the next task

Ask five volunteers to find one plausible role, decide why it is a match, prepare a one-page PDF and track a follow-up. Watch where they hesitate. Ask them to bring a fictional resume. Count completed tasks and record short, anonymous notes with permission. Keep the actual resumes off the issue tracker. Repeat after every two or three changes.

Effort estimates are planning aids. S means a small change in an existing module. M needs several working sessions and tests. L spans multiple modules, platforms or ongoing support. Schedule at most one L item at a time.

## First beta updates

| Order | Improvement | Effort | Check before shipping |
| --- | --- | --- | --- |
| 01 | Add a restore point and exportable backup before upgrades | M | Restore a synthetic profile with notes, documents and deduplication history. Keep credentials out. |
| 02 | Keep a resume revision with each tracked application | M | Reopen the exact version after editing the base CV. Offer deletion by application. |
| 03 | Add a side-by-side PDF viewer with overflow feedback | M | See which paragraph broke the page and edit it without leaving the preview. |
| 04 | Let users pin a degree, employer or achievement before shortening | M | Explain conflicts when pinned lines exceed the page. |
| 05 | Show the source sentence behind every suggested skill | S | A reviewer can spot a negation, academic course or junior qualification. |
| 06 | Test imports against synthetic two-column, accented and wrapped files | M | Detect ambiguous reading order and request correction before tailoring. |
| 07 | Add a first-run demo with an empty-profile exit | S | Reach the first useful search without credentials or real data. |
| 08 | Cover keyboard, high contrast, 200% zoom, screen readers and 320 px screens | M | Complete search, draft and export with keyboard alone. |
| 09 | Run browser and unit checks on changes to packaging or shared UI | S | A broken build fails before a public upload. |
| 10 | Show what changed when a saved search or schedule is edited | S | A user can explain exactly which filters and PDF settings will run. |

**Next up** · Start with 01. New versions contain private PDFs, so recovery and data retention controls are especially useful.

## Make results worth opening

| Order | Improvement | Effort | Target |
| --- | --- | --- | --- |
| 11 | Merge probable reposts using company, normalized title, location and original link | M | Keep alternative links and allow a mistaken merge to be reversed. |
| 12 | Show contract, fixed pay, currency, period and salary range beside the original sentence | M | Never add bonuses to the fixed amount. Display unknowns. |
| 13 | Separate remote location restrictions, time zone and required office visits | M | Distinguish remote within a country from remote anywhere. |
| 14 | Split required, preferred and unclear requirements | M | Link every classification to the posting and allow corrections. |
| 15 | Explain the top three reasons for a match and the biggest gap | S | Users can disagree with the result and adjust a single preference. |
| 16 | Add negative feedback such as wrong field, commute or seniority | S | Preview and undo new rules. No silent blacklisting. |
| 17 | Rank sources by fresh, unique results and show the last successful refresh | M | Flag broken and stale sources even when a cache exists. |
| 18 | Expand through documented public feeds and opt-in company lists | M | Require sample fixtures, backoff, attribution and a disable switch per connector. |
| 19 | Store separate search profiles for distinct career paths | M | Each can use its own base document, industries and geographic limits. |
| 20 | Offer an evidence library of projects and verified metrics | M | Reuse a sentence with its original context and provenance. Keep edits reviewable. |

## Improve the path from match to interview

| Order | Improvement | Effort | Target |
| --- | --- | --- | --- |
| 21 | Add a weekly local report of outcomes by source and resume version | M | Separate applications, replies, interviews, offers and unresolved statuses. Show sample sizes. |
| 22 | Add a ten-minute daily queue | S | Prioritize overdue follow-ups, expiring roles and one practice task. Allow dismissal. |
| 23 | Create calendar exports for interviews and reminders | S | Use a local ICS file with explicit time zone and private notes off by default. |
| 24 | Attach an interview prep sheet to each employer | M | Collect role requirements, questions and real situation-action-result examples. |
| 25 | Add a bilingual practice deck and optional rehearsal timer | S | Explain one useful improvement per answer. Keep the timer optional. |
| 26 | Make contact approval show provenance, recipient, attachment and last interaction | M | Require a fresh review after an address or body changes. |
| 27 | Add local opt-out and cooldown rules | M | A declined contact stays excluded across searches and imports. |
| 28 | Group common form answers by scope and expiry | M | Ask again when a company, currency, time frame or legal wording changes. |
| 29 | Offer weekly goals, avatar accessories and alternate city scenes | S | Progress remains private and skippable. No recruiter sees a game score. |
| 30 | Test a low-stimulation workspace with compact results | S | Preserve the ability to export, track and apply with all game feedback hidden. |

## After the beta proves useful

31. **M** · Add editable DOCX export with stable reading order and a print test on two office suites.
32. **M** · Add an optional second-language resume linked to the same evidence, with independent review before export.
33. **L** · Evaluate a small, optional local text model against the current rules on factual accuracy, latency, memory and unsupported claims. Keep a CPU-only fallback.
34. **L** · Consider a browser helper that imports one selected listing after a click. Minimize permissions and require review on each site.
35. **L** · Add platform adapters for storage, credentials, fonts and scheduling before supporting another operating system.
36. **M** · Investigate signed Windows builds and a verified update path. Budget for certificate renewal and a rollback plan.
37. **L** · Prototype employer-side search using synthetic profiles only. Keep it a separate product boundary. Begin with a voluntary candidate preview and clear withdrawal controls.
38. **L** · Consider a shared service only after budgeting for abuse response, account recovery, moderation, deletion and ongoing support. Never silently publish local profiles or use game data in hiring.

## Release gates and budget

- Test on a clean Windows profile and an upgraded one. Confirm the old plan cannot be duplicated. Leave sending disabled in test environments.
- Require reproducible parsing and an understandable warning for every unsupported document in the fixture set. Never fabricate a credential or achievement.
- Keep a small comparison set of hand-reviewed search results. Track useful matches in the first ten, repeat postings and time to a reviewed draft. A small sample cannot show causation.
- Ask testers whether the game helps them return without pressure. Watch for repeated actions just to collect points. Remove rewards that encourage unwanted contact.
- Avoid recurring hosted services while a local module can solve the problem. Reserve ongoing costs for distribution and feed maintenance before artwork, live AI or multiplayer.
- Delay a stable 1.0 label until upgrade and restore tests, permission checks, keyboard navigation and release verification work on a clean machine. Document remaining limits openly.
