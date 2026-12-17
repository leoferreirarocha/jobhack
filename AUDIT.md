# Resume audit · 0.17.0 beta

## Reproduce a comparison

From a full Git clone with the project dependencies installed, run `python tests/benchmark.py ../jobhack-evidence`. Use an empty directory outside the repository. No model, API key, employer access, private applicant profile or live email account is involved. The runner extracts only the historical Python packages into temporary folders and invokes them in separate interpreters. Use trusted history. It does not replace your working files.

The output includes inputs, per-term evidence, editor text, one-page PDFs, historical text and a CSV. The historical source codes are pinned at 9bf5012 and e01bb7e. The current version is whatever code is checked out. The candidate, ad, named organizations and achievements in the fixtures are fictional. The numbers below are measured results from the Windows run of these fixtures.

| Scenario | Count | Starting CV | JobPilot 1.0 | JobHack 0.16 | JobHack 0.17 | Gain over input |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Evidence split between documents and declarations | 10 | 25.0 | 25.5 | 57.1 | 88.8 | +63.8 pp |
| Already aligned | 10 | 80.0 | 81.3 | 83.7 | 88.8 | +8.8 pp |
| Combined | 20 | 52.5 | 53.4 | 70.4 | 88.8 | +36.3 pp |

All four columns use the same 0.17 vacancy priorities, headline exclusion and scorer. Historic outputs retain their actual wording. The CSV also reports 0.16 native scores and chosen version numbers. JobPilot only received material its historical button could use. This comparison measures the end-to-end product including access to additional evidence. It does not isolate copywriting as an independent variable.

The two scenarios within each occupation use the same underlying career. One includes a project and a key activity in the primary resume. In the other they live in a separate authored document and one tool is declared in the profile. The converging results measure whether splitting evidence harmed the draft. These are development examples, with shared templates and vocabulary. They cannot establish labor-market performance, a universal improvement threshold or commercial ATS acceptance. The 20 cases improved, none tied and none declined. A separate transfer case deliberately scores zero for unsupported direct requirements.

## Findings and interventions

| Stage | Reproduction or implementation evidence | Change |
| --- | --- | --- |
| Original button | At 9bf5012, public/app.js sent up to 25 common terms. jobpilot/documents.py draft inserted an objective, up to nine highlights and sorted eligible bullet runs. | There was no model prompt or response parser in that flow or in 0.16 tailoring. The optional coach stays separate. |
| Job and source | At e01bb7e, public/studio.js passed the job ID and recipe. The card's sourceNum did not reach optimizer.manual. The PDF winner supplied the reported starting score. Five split cases compared with a different version, and each dropped an earlier role heading. | The button pins the displayed source. The editor can show the exact source text and always measures against it. Explicit recipes, area searches and approved multi-source comparisons retain distinct behavior. |
| Posting | 0.16 requirements.py used 5/4/2/1 weights with no separate responsibility tier. The nursing aligned fixture got a native zero. | Parse roles, required terms, responsibilities, context and preferences with weights 5/4/3/2/1. Exclude recognized benefits sections and recruiter contact lines. Separate licenses, degrees, years and levels for manual checking. Role-based drafts use listing frequencies. |
| Inventory | At e01bb7e, optimizer.manual required a nonzero equipped version before recovering projects or matching role examples. knowledge.pool mainly supplied labels. | knowledge.consolidate also works with the primary CV. A dated, matching heading is required for work bullet recovery. Projects remain intact. Qualified language, education and credential rows can return with their headings. Preserve the active identity and restrict approved plans to their own frozen inputs. |
| Writing | rewrite.revise had only a few lead-ins and could exit before revising any work. A hard cap of 14 labels cut an 18-term source from 58 to 47 on its own rubric. | occupations.py holds bilingual terms and career packs. narrative.py plans scope, revises responsibility clauses and prioritizes new evidence. The focused pass runs first. The control now keeps all 18 terms and scores 59 with zero applied examples. |
| Selection | A high-scoring first edit could prevent a focused trial. The best trial could still be weaker than the input. | optimizer.optimize ranks printable variants. refinement.finish measures the winner, tests evidence restoration and source-preserving repairs after a loss, and can fall back to the printable original. test_measured_repair_after_context_loss forces both short and long failures. |
| Editing and storage | service.action calls career.craft, which records the exported PDF or returns its existing ID. The editor displays returned text. | Re-read every benchmark revision and independently recalculate the score. The browser test changes the draft, checks overflow, compares PDF bytes, restores an editable copy and rechecks persisted deletions. |
| Deletion | In 0.16, versions.js sent users back to history or collection. Other document references offered no removal action. | documents.js supplies contextual controls, confirmation, redraw and invalidation. Removing a referenced source pauses delivery, resets active and stored career selections and preserves application records. A single-document removal does not erase independent exports, backups or copies in other revisions. |

## Evidence model

For each recognized requirement, use the strongest supported alternative once. Award 55 points for a direct term or explicit equivalent, 25 for documented use, 10 for early examples or documented credentials, and 10 for summary or leading skills. Divide the weighted sum by total requirement weight, then round once. Duplicates do not accumulate. Targets and contact lines are excluded. Explicit choices such as “A or B” form a single requirement. A related tool can inform the narrative without claiming a missing tool. A vacancy with no recognized requirements has no numerical score.

The comparison is between unaugmented document text and the actual final draft. Search may additionally show equipped items. Live edits recompute the breakdown. Practice proposals stay outside the resume and delivery. If the source cannot fit on one page and no printable attempt preserves the score, the editor shows the measured loss and the optimized delivery path holds it for review. There is no score floor or synthetic bonus.

## Quality and limits

The ten controlled occupations cover law, education, mathematical research, software, administration, marketing, engineering, analytics, HR and healthcare. The runner checks one-page extraction, text equality and repeatable PDF bytes in the same environment. A missing-field counter checks name, email and delimited role or degree lines. Word-order similarity, bullet differences and rewrite counts flag shallow changes. They are diagnostics, not a human quality grade.

Review dates and quantified scope. These rules are strongest with plain headings, consistent role names and dates, and one activity per bullet. They cannot infer every profession, translate an entire work history, reconstruct multi-column reading order reliably, certify eligibility, or decide whether a required professional license is valid. Do not publish applicant material as a test fixture. For future validation, collect independent anonymized inputs, run a blind human review and track omitted claims separately from score changes.
