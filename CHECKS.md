# Checks

Run these checks from the repository root with the Python dependencies, Playwright and a Chromium test browser. Tests use synthetic identities. No test submits an application. For browser scripts using a different interpreter set `JOBHACK_PYTHON` to the Python executable that has the application dependencies.

- `python -m unittest discover -s tests -q` exercises the local engine, pilot, PDF, restore and service contracts.
- `python -m unittest tests.test_apply_answers tests.test_apply_corpus tests.test_apply_queue tests.test_apply_browser tests.test_apply_person` covers the application engine: answers, a simulated campaign of 4,200 jobs with a crash in the middle, reports, email and forms on local copies of each portal. The browser module is skipped when no Chrome or Edge is available. Outside Windows set `JOBHACK_CHROMIUM` to a Chromium executable.
- `python tests/check_center.py` drives Application Profile Setup and the Automation Center against the same local portals.
- `python tests/check_guide.py` walks through the guided first use, from an empty profile to a pilot waiting for authorization.
- `python -m unittest tests.test_watch tests.test_updates` covers the email reader with a simulated mailbox, the daily summary and the update with a simulated release.
- `python tests/check_windows.py` installs, opens, updates and removes the real installer. It changes the Windows account it runs in, so it only starts with `JOBHACK_CLEAN_WINDOWS=1`, on a disposable machine. `.github/workflows/windows.yml` runs it on every push, after the full suite.
- `python tests/check_fill_engine.py` checks JobHack Fill answering a form with the desktop engine.
- `python tests/check_listings.py` runs the posting reader against intercepted offline documents. This covers the individual page, search panel, selected text, late content and structured markup.
- `python tests/check_fill.py` checks a temporary unpacked extension with a disposable website. It includes an in-tab job change, the second download of an existing file, automatic reconnect after a tab and port change, explicit disconnect, five skills extracted from the downloaded PDF and an explicit prompt before replacing a changed posting.
- `python tests/check_preview.py` exercises paging on 3,001 synthetic records, sorting, navigation, skill confirmation, PDF, career filters and the pilot summary. Timings are machine dependent.
- `python tests/check_access.py` inspects two accessibility trees and keyboard focus across five viewport sizes. It checks that two identically titled jobs are distinguishable, focus returns to the exact opener and a stale desktop response produces a localized alert. For optional simulated speech, point `JOBHACK_VIRTUAL_READER` to the unmodified `package/lib/esm/index.browser.js` from the npm tarball for `@guidepup/virtual-screen-reader@0.33.0`. The test checks the file digest and serves it locally in the disposable page only. The application does not ship this dependency. Record human feedback separately.
- `python tests/check_instance.py` exercises two Windows launches in a temporary profile. It intercepts the browser launch.
- `python tests/check_ui.py` and `python tests/check_companion.py` cover the full desktop and mobile workflows.

## Pilot with real portals

No automated check contacts a real portal. Before releasing a change to an adapter, start a campaign with **Pilot** on. Review each prepared form and authorize up to 50 applications that you want to send, on two portals or more, then compare the receipt with the confirmation shown by the portal and by email. Keep the campaign paused if a result is uncertain.

## Release

1. Change `VERSION` in `jobpilot/version.py`, `extension/manifest.json` and wait for the Windows workflow to pass.
2. Push the tag `v` + version. The workflow builds again, checks that the versions match and publishes `JobHack-Setup.exe` and the ZIP. Creating the release on GitHub with a new tag has the same effect: the files appear when the workflow ends. Installed copies offer the update within a day.
3. Signing starts by itself once SignPath accepts the project. Add the secret `SIGNPATH_API_TOKEN` and the variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT` and `SIGNPATH_POLICY` in the repository settings. Link the repository to the GitHub.com trusted build system in SignPath. The artifact configuration has to accept a ZIP with either file:

   ```xml
   <artifact-configuration xmlns="http://signpath.io/artifact-configuration/v1">
     <zip-file>
       <pe-file-set>
         <include path="JobHack.exe" product-name="JobHack" min-matches="0" max-matches="1" />
         <include path="JobHack-Setup.exe" product-name="JobHack" min-matches="0" max-matches="1" />
         <for-each><authenticode-sign /></for-each>
       </pe-file-set>
     </zip-file>
   </artifact-configuration>
   ```

   Approve two requests for each tag, first the app and then the installer. Each one waits up to two hours. These steps have not run yet, so check the configuration against the [SignPath documentation](https://docs.signpath.io/artifact-configuration/) when the project is created.

## Browser update checklist

Ship the browser companion with each desktop update. Keep one unpacked folder per channel so subsequent builds can update it in place. Back up the prior package outside that folder. The stable and preview extensions must use separate paths, names and shortcuts.

1. Build into a staging folder. Quit the desktop app and wait for it to close before replacing the executable. A running PyInstaller process loads modules on demand from the original file. Never rename or overwrite it while running. Compare the packaged extension with the source, including the manifest, scripts and icons. Review permission changes before proceeding.
2. For an existing unpacked installation, update the files in its original directory and reload its own card in Chrome. A new install is only needed for a new channel or a missing installation.
3. Check the displayed version and assigned command. Open the matching desktop app and pair the extension from the local tab. Check the port and delivery state. Test a page reload and then restart JobHack on a new port. Verify automatic reconnection, the Open button, explicit disconnect and cold start separately. A browser may ask before opening the registered application.
4. Open a listing and verify its title, company, canonical URL and draft. Switch to another listing and confirm the previous score and download action disappear before analyzing again. Do not submit a form during a smoke test.
5. Check accessible names on two results with the same title. The employer should identify each button. With a screen reader, open one result with Enter, check the announced dialog, move through its controls with Tab, then press Escape and verify focus returns to the originating result. Repeat at 200% zoom. Log human feedback separately from the accessibility tree.

## Live release gate

A fixture pass is insufficient to validate a changing job board. Pair Fill Preview only to the preview app. Check both an individual job and a search panel with an authorized session. Compare title, advertiser, description and canonical ID with the page, then switch roles and repeat. Stop at a rate limit, login prompt or security challenge. Verify the browser download and compare its contents against the saved version. Keep the preview isolated until those checks have passed.

## 0.20.0 beta checks

Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest discover -s tests -v` with the dependencies in requirements.txt. For browser checks also install Playwright in the development environment, install Microsoft Edge and run `python tests/check_ui.py`. The profile is disposable. Mail transport and data refresh are simulated in delivery tests. No test needs access to a real mailbox or a candidate account.

## Import, outcomes and seasons

- Run `python tests/check_fill.py` with a temporary browser. It exercises one structured posting, an ambiguous page and a malformed JSON-LD page with an HTML fallback. A reviewed listing reaches the local job reader and PDF preview. The application fixture must receive no submission.
- Run `node tests/review.cjs` to check that the change segments reconstruct both documents across 1,001 synthetic comparisons.
- Run `python tests/check_ui.py`. Check arrow navigation, the select focus guard, comparison highlights updated during edits, an upcoming contact, profile goals, scene persistence and grouping by version, company and profession.
- Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest tests.test_outcomes tests.test_optimizer` for legacy history, repeated imports, manual changes of stage, SMTP acceptance, unlocks and monthly day counting. Exact links require known resume numbers. Do not infer a historical PDF from the currently equipped version.

## Job reader and shortcuts

- In `tests/check_ui.py`, check the home screen for an affinity filter without an optimization target. Open a posting and jump to the last section. Compare the score, expand rewrite tools, edit and download a PDF. Check both a short posting and a long one on a 390 px screen. Reduced motion keeps section navigation and the mobile tailoring shortcut.
- Enable optimization in a disposable plan, check 30 and 50, enter an invalid range, then save 40 and 88 with sending off. `tests/test_optimizer.py` also runs a two-stage 30/50 skills plan against two fictional jobs with mocked delivery.
- Run `python tests/check_fill.py` with Playwright Chromium installed. The extension and local server use temporary profiles. Check reviewed fields, tab connection, unsaved changes, transfer of selected text as plain text and invalidation after reload.

## Skills-only tailoring

Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest tests.test_skill_tail -v`. The posting button and batch drafts send `skillsOnly: true` to the draft action. Compare the source and stored PDF when .NET, Azure, API, JavaScript and React appear only in the description. The checks also cover declared skills without job history, unfamiliar tools, repeated adaptation, switching jobs, overflow and an optimized plan with frozen approvals. The browser suite exercises both **Tailor resume** and **Full rewrite**.

## Multiple pages and pilot attachments

Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest tests.test_archive tests.test_optimizer` for page geometry, wrapping, extracted text, archive integrity and a simulated email with a multi-page PDF. Check that the preview and the simulated attachment contain the same list of skills. In `tests/check_ui.py`, the browser scrolls to the last page of a long document, shortens it to one page and downloads two- and three-page examples from the base editor.

## End-to-end comparison

Run `python tests/benchmark.py ../jobhack-evidence` from a full clone. Inspect the per-case source and tailored PDFs, inputs and score components. Compare the historical plain text using the same weights. See [Audit](AUDIT.md). The strategy tests also inject an evidence loss, cover an oversized source, test role transfer without tool substitution, and verify restart behavior after removal.

## Rewriting and inventory

Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest tests.test_rewrite -v`. The fixtures exercise one-click drafting without network access, English and Portuguese aliases, alternative tools, negative evidence, skill levels, distinct identities, exact dated role matching, encrypted-backup data, enrollment warnings and frozen declarations. A controlled set of incomplete resumes covers art, back-end development, education, legal work and data analysis. The tests measure specific fixtures only. They do not establish a minimum gain for arbitrary postings.

The browser suite opens localhost, checks declaration editing, filters the collection, cancels one deletion and confirms another. For an end-to-end private check, copy only the necessary posting, resume and user-authorized skills to a disposable profile. Compare the selected base with the editor, the downloaded PDF bytes with the stored archive, and the extracted text with the draft. Never commit the fixture or screenshot from a real applicant.

## Affinity and optimization

Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest tests.test_optimizer` to check negative phrases, title exclusion, leading skill positions, two resumes with identical terms but different evidence, focused cuts, the three search modes, duplicate sources, one-page output, per-job selection, frozen approvals and both score gates. A fake transport verifies the attachment for each of two different jobs. Tests also cover one-time recipes, chapter rewards and contact history.

In the browser suite, check hover and keyboard help, the filtered empty state, the optimizer, different coverage and affinity deltas, crafted drafts, plan persistence, chapter claims and the contact timeline. Run `python tests/check_fill.py` in the Playwright environment to exercise the unpacked extension on a local fixture. No external form is submitted.

## Career map, resumes and delivery

Run `python tests/check_companion.py` with Playwright Chromium, the JobHack Python environment and an optional `JOBHACK_SHOTS` directory. The synthetic server delays the import so the test can switch views and edit an unsaved resume. It checks the narrow and desktop source rows, language selection, PDF name, company map, recommendations, review preset and frame unlock. `tests/check_fill.py` exercises the panel document and popup with temporary data. Neither test registers an OS handler or sends mail.

Run `python -m unittest tests.test_station` for encrypted cross-profile restores, wrong passwords, tampering, invalid links, duplicate protection, career gear, one-page templates, area filters, job details and an approved snapshot tested with a fake mail transport. The browser test also checks that each map landmark stays in its own position with motion disabled. Read the simulated message, inspect one private batch and test the backup restore in a disposable profile. Check geometry on 390 px and desktop widths.

## Career packs and local tools

Run `node tests/fields.cjs` for the 16 built-in packs, 48 specialties, two scenarios per branch, four difficulties and extra drills. The length test reports performance for always picking the longest or shortest answer on three-option career questions. A mixed career can combine any three distinct specialties.

The browser test uses a synthetic profile, checks that game shortcuts require a career choice, switches to teaching, verifies the branch and retry flow, ranks a project, builds a custom museum education track on mobile and returns to the original character. Python tests check class-specific filters and progress, reset, local dates, feed transitions, remote restrictions, record validation and a mocked loopback model. A real model and real delivery are outside the automated suite.

## Game roles and interview difficulty

Run `node tests/questions.cjs` from the project root. The check loads the same questions as the browser. It compares shortest and longest picks by characters and words against uniform guessing at each answer count. Ties split credit equally. It also checks answer uniqueness and the progression from two through five options.

| Test | Expected result |
| --- | --- |
| Four levels | Each level has three rounds. Technical cases differ by seniority and role. Both English and Portuguese have 49 bank entries. |
| Game queries | Type Portuguese and English role names. Verify description-only engine matches, role boundaries, geography, exclusions and pay constraints. |
| Source quality | Check studio cards with shared links, incomplete previews, dates, active indie links, duplicates and contractor pools. |
| Source failures | Retry a transient gateway error once. Honor rate limits and retain stale records after failure. |
| Mail isolation | A discovery-only job cannot appear in the saved queue. Verify that a game search leaves the plan and source subscriptions unchanged. |
| Browser | Switch between engine and location shortcuts. Test the evidence filter, source list, return to the earlier search and 390 px layout in Portuguese. |

## Collection, progress and browser assistant

| Feature | What to check |
| --- | --- |
| Collection | Generate a role and a job PDF. Repeating the same draft reuses its number. Edit a copy and reopen it after restarting. |
| Search | Compare 5/6 and 6/6 terms. Equip a revision, download it and confirm the saved plan, base and subscription are unchanged. Delete the active version to restore the main one. |
| Skill paths | Reject skipping a node, unlock its successor and keep each reward unique across restarts. |
| City | Check the stage after gaining XP, then reopen the WebGL skyline. |
| Weekly | Verify frequency order, a frozen sample, edits without duplicate XP, Monday rollover, note retention and profile reset. |
| Interviews | Exercise all four choice counts across five families and a general case. Complete a job-specific boss. Check that repeat victories preserve first-win bonuses. |
| Fill | Run `python -m playwright install chromium` then `python tests/check_fill.py`. The fixture installs the unpacked extension in a disposable browser. Verify no default selections, no overwrite of a late edit, no submission and no changes to unchecked fields. |

## Documents and delivery

| Feature | What to check |
| --- | --- |
| History by job | Save twice, edit, replace the base resume and reopen the first version. The original bytes and style survive. |
| Archive integrity | A changed file fails verification. Deleting an attachment leaves the duplicate guard in place. Full reset also clears versions. |
| Live preview | A valid draft renders as a PNG of the generated PDF. Check zoom, rapid edits, overflow and recovery. Check the base editor and individual job editor. |
| One page | Read the PDF back in order and inspect a rendered sample separately. The check cannot certify third-party hiring systems. |
| Email queue | Show saved-plan results by eligibility. A selection needs approval and a fresh check. Changed text or location invalidates the old selection. |
| Scheduled delivery | Check the daily cap, archived attachment bytes, status transitions and duplicate prevention with simulated mail. A timeout after reservation stays uncertain. |
| Portal handoff | Portal results stay manual. Users can tailor a PDF and follow the original employer link. No hidden submission occurs. |

## Interactions and play

| Feature | Exercise |
| --- | --- |
| Defaults | In a new profile, verify dark theme, game panels, motion, sound and shake. Explicit saved preferences persist. |
| Motion | Check listing entrances, hover lighting, button feedback, the skyline parallax offset and animated progress. |
| Scrolling story | Switch among three districts. Scrolling a chapter updates the district label, active tab and camera target. |
| 3D | Use WebGL to render the city, rotate it by dragging, choose a tower via keyboard, then exercise the fallback with WebGL unavailable. |
| Sound | Check that the audio context runs after an interaction and synthesized oscillators start. Mute controls future cues. System volume is unchanged. |
| Interview duel | Exercise both a correct and an incorrect answer. Check combo gain and reset, impact motion, explanations and the final result. |
| Unlocks | Win a crown, equip it, reload, then verify the selected item. A locked item cannot be selected through the settings endpoint. |
| Multi-step missions | Verify the daily writing bonus and unlocked accessories. Refreshing an action does not multiply its daily reward. |
| Accessibility | Check light mode, game visibility, disabling sound and animation, OS reduced motion, English and Portuguese, and navigation at 390 px. This is a targeted check, not a full accessibility audit. |

![Fictional interview challenge with original pixel characters](arena.png)

## Distribution

Check clean-profile startup, public source and archive contents, a matching SHA-256 for the public ZIP, launch of the extracted executable and the local HTTP response. No user profiles, test outputs, mail credentials or personal resumes belong in the repository or release assets. Only fictional sample screenshots are used here.
