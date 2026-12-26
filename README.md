# JobHack · 0.21.2 preview

**Job hunting that feels like a cheat code.**

Find jobs, tailor a resume for a role or a single posting, and review introductions to hiring teams. JobHack runs on your own Windows PC. The interface is available in English and Brazilian Portuguese.

**Free to download and use.** No JobHack account, cloud AI subscription or API key is needed. Public listings need internet access. Optional email delivery uses your existing SMTP account.

![JobHack search results for three fictional game design roles](preview.png)

## Preview 0.21.2

This is a parallel test branch. Keep your regular installation, profile and browser extension. Run the preview from its own folder. It has a different Windows task, shortcut and local data directory. It starts without email authorization. The public beta remains on the main branch.

- Choose **Adjust skills** for a targeted list or **Reorganize resume** to revise the professional sections. Both modes append recognized requirements and preferences to Skills. Review the generated list for accuracy before sharing. Only confirm skills that belong in your profile.
- Compare the source with the result and check the live PDF. Use browser Back to return to the job and resume unfinished edits in this tab. Save a version before closing the browser.
- Search and Fill share one selection policy. **Best · any language** can favor a different language. **Best · listing language** limits the comparison to a matching language when recognized.
- **Automation Center** in Autopilot fills and submits forms on Greenhouse, Lever, Ashby, Workable, Gupy and ordinary employer sites, after you complete **Application Profile Setup** and authorize the answer rules. Start with the pilot, which asks before each submission. It has been tested on simulated portals only. Read the [guide and limits in Portuguese](AUTOMATION.pt-BR.md).
- The email plan is separate. Review its approved destinations, saved sources and schedule. Confirmations made later do not change the saved authorization.
- Use the optional workspace backup to include local job history, reports and outcomes. Test a restore in the separate preview before modifying any existing profile.

See [verification and limitations](CHECKS.md) before using the preview. The screenshots below show earlier builds.

## Previous beta 0.20.0

**Paste a job URL and keep working.** In **Add job**, paste a public HTTPS listing and choose **Import job**. A progress card follows you between screens. Check **My jobs** for the saved result. JobHack reads structured postings and ordinary HTML without cookies or page scripts. Review imported details, especially pay, company and location. For a login wall or a page rendered only by JavaScript, open the job in your browser and use Fill, or expand the manual form.

**Go beyond the catalog.** In **Job sources**, enter the URL of a Gupy, Greenhouse, Lever, Ashby or Workable board, an RSS or Atom feed or a page with JobPosting records. A generic feed uses its configured name when the employer is missing. Public web feeds require manual application review. Use public links without private access codes. URLs and extracted details are stored on your PC.

**Keep a base per language.** Save the main resume, then open **Resume → Add language**. Upload another file, paste its text or select a compatible version with the same name and email. With the main resume active, a detected posting language can select a linked base. Explicit selections take priority. Detection covers English, Portuguese, Spanish, French and German, and short or mixed descriptions can remain unclassified. The original text stays in its own language. Downloads use a professional name such as `Alex Costa - Data Engineer - Resume.pdf`.

**Autopilot** is in the main navigation. **Set up review mode** prepares a daily plan with a 30% starting match and 50% final target. Review it and save to schedule it. This shortcut leaves delivery off. In the optimizer, opt in to language bases to include their current copies in the approved plan. Subsequent edits require saving the plan again. Matching URLs and possible repeats across sites are held for review. Similar titles at the same company can describe different openings.

**Find a pattern.** Interview recommendations use roles recorded in your own interview history. Open **My jobs → Company map** to explore companies grouped by listing count and filter by location, work model or role. The diagram is a company network. Each monthly specialization can earn a profile frame after reaching the selected goal on at least two different days. **Preferences** offers lightweight, balanced and full-effects presets.

## JobHack Fill 0.21.2 Preview

![JobHack Fill](extension/icons/icon-48.png) [Browser setup](#optional-browser-assistant)

1. Load the preview extension as a separate unpacked folder and pair the preview tab. **Alt+Shift+K** opens the panel for the current tab when the browser assigns this shortcut. Keep the original **Alt+Shift+J** binding for 0.20.
2. On an HTTPS posting choose **Show affinity on listing**. Review possible duplicates and public recruiting contacts in the panel. Only the score badge is shown on the page. A site can observe that an element has been added.
3. **Download tailored PDF** requests a file from the paired tab. Check the browser’s download list to confirm it was saved. **Download again** reuses the same version while the listing, source and session are unchanged.
4. Scan a form and review each answer. Remembered answers are scoped by site or form and expire after a selected period. A saved answer still needs your approval before filling. Delete it under **My answers**.
5. **Open JobHack** returns to the paired tab. For a cold start, first choose **Preferences → Enable extension shortcut** in the Windows build. Packagers may also run `JobHack.exe --enable-fill-launcher` with the user's consent. This optional per-user `jobhack-preview://` handler launches the current executable and ignores URI data. Browsers may ask before opening it. Remove the shortcut in Preferences before moving the executable, or update it from the new build.

The extension requests the [side panel permission](https://developer.chrome.com/docs/extensions/reference/api/sidePanel), [temporary tab access](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) and scripting. It requires no persistent host access.

## What's new in 0.19.0

**Bring in a job without copying it.** Connect the [browser assistant](#optional-browser-assistant) on the JobHack tab. Open one HTTPS listing and choose **Import full job**. The browser looks for [JobPosting data](https://schema.org/JobPosting) and recognizable page sections. Review the employer, title, description, location, work model and public link before saving. If the page has several jobs or hides its details, select a passage and use **Clip selected listing** instead.

![JobHack Fill popup connected to the local app](fill.png)

**Browse with ← and →** inside a job. The counter follows the filtered sort order. A focused form control keeps its native arrow keys. Choose **Compare changes** in the resume editor for a side-by-side view of the source and current text. Turn off **Changes only** to see surrounding lines. Large documents may be compared in blocks.

![Fictional draft compared with its source](changes.png)

**Track results.** When you change a job to Applied, Interview or Offer, record the resume used and adjust your profession label. Under **My jobs → Application performance**, group by resume, employer or profession. Each job counts once. Interview rates count only recorded interviews. Closing a job or stopping tracking preserves its history. Removing a PDF leaves its number in the report. Older records can have an unknown date or resume. An email accepted by the SMTP server links the exact local PDF to that job. Acceptance is not proof of delivery to the inbox.

**Stay on top of follow-ups.** The bell combines listing changes with jobs and recruiter contacts due today, overdue or coming up within seven days. Record an activity or change a reminder from there. This dashboard runs inside JobHack. It sends no messages or system notifications.

**Personalize your season.** Open the profile for monthly goals and four city palettes. Progress counts distinct days of searching, drafting, practice and follow-up. Goals persist at the monthly reset. The skyline gains lights as the account levels up. Blue hour unlocks at level 2, Solar flare at 3 and Aurora at 5. The game's motion preference and the system reduced-motion setting control screen transitions.

## Reading jobs

**Open a job → check the fit → tailor.** Use the three section shortcuts to move between the match, the original description and the team or interview tools. Select the source resume beside **Tailor resume**. Open **More resume options** for full rewrites and custom drafts. The editor keeps the PDF next to the text on wide screens. Use **Back to job** to return to the listing.

![Requirements, job text and resume choice in a fictional game design listing](reader.png)

**Find jobs** keeps the affinity filter. Saved searches, equipment and the form assistant live in **Search tools**. For a manual rewrite target use **Resume → Optimizer**. In **Autopilot**, enable **Optimize each application** to choose two independent cutoffs. A new configuration starts at 30% for the main resume and 50% for the tailored PDF. The preview explains each change before saving. Existing authorized plans keep their own rules.

**JobHack Fill** can now bring selected job text into a draft, read a reviewed contact card and take you to your local Autopilot settings. See [browser setup](#optional-browser-assistant). All browser shortcuts are optional.

## Tailoring and PDFs

Choose **Adjust skills** to merge recognized posting skills into the final Skills section, or **Reorganize resume** for broader changes and the same skills pass. The list has no 12-item limit. Profile declarations remain available between jobs.

The editor and Fill downloads include recognized required and preferred skills, even when your source does not name them. The parser skips explicit contradictions, benefits and credentials. It can miss ambiguous names or mistake prose for a skill. Remove anything inaccurate before you share the PDF. The editor measures the visible text. The inventory excludes unconfirmed posting terms from evidence for future jobs.

Autopilot previews include the same additions on tailored plans. Existing email authorizations do not expand. If a draft contains unconfirmed terms, delivery waits for review unless you explicitly enable **Allow email delivery with skills added from the listing only** and save the plan. This does not waive delivery filters, proof requirements or portal review. Keeping that option off is recommended if you need to verify unfamiliar terms.

The live preview, audit, version history and downloads support multiple A4 pages. A small suggestion appears below the preview when there is more than one page. Scroll to check the breaks, or keep typing to see the new layout. The preview updates as edits settle.

## Full rewrite in 0.17

1. Open a posting and choose a resume. **Full rewrite** uses the source displayed on the listing. The focused pass recovers relevant work and projects from compatible authored versions, with your profile declarations and equipment.
2. Open **What changed** to inspect examples, emphasis, gaps and practice ideas. Select **Compare source** for the original wording. Edit any part and check the live PDF before saving. The optimizer can retry when the draft loses evidence.
3. Remove a stored document with the trash button beside its name. Confirm the exact version. Deleting a document referenced in an approved plan pauses automatic delivery. Exported files and existing backups remain separate.

Read the [audit and reproducible benchmark](AUDIT.md) for results on 20 synthetic scenarios across ten occupations. The score measures evidence visible in a document. It cannot guarantee a minimum gain or predict hiring.

## Features introduced in 0.16

- **Full rewrite** rewrites the summary and selected activities, ranks complete projects and work examples and restores relevant skills from your local profile. One click creates an editable, one-page draft. The entire drafting path works offline with cached postings and needs no language model.
- **Profile skills** stores up to 150 declarations. Add them once under **Resume** or **Collection**. Separate skills with commas or new lines and include qualifiers such as “basic SQL”. Only add skills you can demonstrate. The editor identifies which terms came from the profile or another version.
- **Collection** has a filter for position, employer or revision number. **Delete** removes a single revision after confirmation. Your main resume and delivery history stay intact.
- The app opens at **localhost** on a dynamically assigned port. Keep using the executable to open a session. The server binds only to the local loopback interface.

## Features introduced in 0.15

- **Affinity** lets you filter and sort jobs using your main resume alone, the equipped resume with items or the best compatible version in your collection. The badge identifies the winning version for each listing.
- **Optimizer** tests one-page drafts against a target. See which version won, which achievements it retained and which requirements still need evidence. **Craft a resume** lets you pick one source and up to eight confirmed items for a single posting.
- **Autopilot** can use a separate entry minimum for your main resume and a final score target for the actual attachment. Existing plans keep their previous rules until you opt in.
- **Campaign** adds four chapters with one-time XP rewards. **Market** counts missing skills and links back to openings. Contacts now include a local activity history and a next follow-up date.
- **Brazilian employers** now includes 45 public Gupy boards. Hover or use the keyboard to see tips on tools such as the career map and 3D city. Press Escape to close a tip.

![Six regions and a career preview in the interactive map](map.png)

## Download for Windows x64

1. For this preview use the executable from an isolated build of this branch, or run the Python version below. The stable release does not include the changes in this preview.
2. Keep **JobHack.exe** and its **extension** folder together in a separate folder. This preview is unsigned.
3. The app opens in your default browser on a private localhost address. Keep the link private. Use the settings gear or **Português** in the footer to switch languages. On small screens use the menu at the top.
4. A new profile starts with 40 connected sources, a Brazil location filter and no scheduled tasks or sending permissions. Clear the location to explore worldwide. Existing profiles keep their sources.

**Testing side by side** · This branch does not migrate the existing database or replace the previous scheduler. Use a disposable profile or import a backup. Before any real application, verify the preview’s separate delivery settings.

## Careers and tools in 0.13

Select **Choose a career** below the search box. The app suggests a starting point from your titles and resume. You decide which character to use. **Search this field** applies the selected role keywords. **Mix specialties** builds a custom career from three branches. For example, a museum educator could combine learning goals, visual composition and teamwork. The 15 career areas and a transferable skills pack provide 48 specialties in English and Brazilian Portuguese. Results depend on coverage in the connected sources. Add a listing manually for roles outside the catalog.

![Career chooser with fictional profile](careers.png)

- The profile shows account level, active character level, eight achievements, streaks, recorded applications, resume versions and correct answers. Open **Achievements** to inspect progress. Classes remember their filters, equipped resume, character and practice. The main resume, job tracker and existing scheduled plan remain shared.
- **Alerts** shows changes since a successful check. Check the original posting for suspected closures. Failed checks do not close jobs. A partial preview is labeled separately.
- **Workbench** contains a local portfolio, recruiter follow-up dates, a freelance exchange and additional drills. Add project descriptions, links and skill tags. Open a listing to see up to three matches and the terms behind them. You can exchange freelance and question packs as JSON. There is no public marketplace server.
- **Remote from Brazil** lists cached jobs mentioning Brazil first, then possible worldwide or regional matches. A signal does not confirm work authorization. Game careers also include a small directory of studio sites and career pages, with a link to the [Brazilian games directory](https://www.industriadejogos.com.br/empregos/talent-pool/).
- **Local AI review** in the listing uses an optional installed Ollama model for one written answer or resume excerpt. Use [local-only mode](https://docs.ollama.com/faq) and review the output yourself. The app does not install a model.

See [Modules and contribution guide](MODULES.md) for data boundaries, new career packs and test commands.

## A first session in five steps

1. Open **Resume**. Add your base resume and save it locally.
2. Under **Find jobs**, enter a title and a location. Save a search you would like to repeat.
3. Open a match. Compare excerpts before deciding whether a shared keyword is relevant.
4. Tailor a draft, review the actual PDF, then use the original posting to apply.
5. Return to **My jobs** to record the outcome and schedule a follow-up.

No game activity, score or level is required to use any job tool. The settings gear switches between dark and light, turns off the game interface and controls sound, motion and reward shake. New profiles use dark mode with the game, motion, sound and short shake effects enabled. Sound starts after an interaction. Existing preferences and system reduced motion are respected. Select your avatar to choose a character, practice a three-round interview challenge or see daily goals. Daily activities earn XP once per local day. Skills, weekly practice and interview bosses have separate one-time rewards. Every 100 XP adds a level. Skipping days is fine. The game profile stays out of exported documents and email.

### Explore Career City

Use **Explore city** to rotate the WebGL skyline. Drag, press the arrow keys, select a numbered tower, or scroll through the mission chapters. On small screens use the three numbered tabs. When WebGL is unavailable the map becomes a still scene with the same mission controls.

| District | Finish these tasks on the same local day | Bonus |
| --- | --- | --- |
| Signal Hill | Save a search and bookmark a job | 15 XP |
| The Printworks | Tailor a draft, run the PDF check and save a version for a job | 30 XP |
| Sky Arena | Complete the interview duel perfectly and schedule a follow-up | 25 XP |

Open **Inventory** to equip unlocked accessories. A perfect practice match earns a crown. Saved jobs unlock an orbit, saved versions unlock wings, The Printworks unlocks a star and level 3 unlocks a comet. Inventory unlocks are permanent for the current profile. There is no penalty for a wrong answer or a missed day. You can complete all three missions without emailing anyone.

![Interactive WebGL map of three job-search missions](city.png)

### Specialize and grow the city

- Select **Skill tree** in your active career. Each specialty has two situations and a private field note. Technical careers also keep their earlier advanced exercises. Solving a node for the first time earns 15, 25 or 40 XP. Practicing never adds a skill to your resume.
- **Career City** grows through five stages. Every 175 XP and every three completed nodes contribute a stage, up to the maximum. Return to the map to see new buildings and infrastructure.
- **Weekly** counts the most frequent skills in fresh results matching your current filters. On the first visit with usable results each local week, it keeps up to three targets until Monday. Plan an exercise and describe how to check it. Each saved exercise earns 35 XP once. You can revise notes during the week and read earlier entries in the **Practice notebook**.
- Select **Train for this interview** on a listing to face a boss. Pick one of four difficulties and work through three rounds with two to five choices each. The simulation uses the employer name, role and recognized terms. Five job families have dedicated technical cases. Unity and Godot development interviews add engine-specific questions at levels two through four. The 49 original entries are supplemented by 96 career prompts and four extra duel categories. Move from identifying a principle to diagnosing a failure and selecting a controlled experiment. Wrong answers reflect common mistakes, and the order is shuffled. Missed specialty topics take priority with another situation in your next duel. The questions are fictional. A perfect score earns a first-win bonus per job, with additional first-win rewards for higher tiers.

![Three sequential challenges in the game design path](tree.png)

## Make a resume

Open **Resume** and import a text-selectable PDF (up to 20 pages), DOCX or UTF-8 TXT, up to 6 MB, or paste the text. Put your name first and your contact details immediately below it. Check extracted dates and line breaks. Use familiar headings such as Experience, Projects, Skills and Education. Keep a job title, employer and dates together above each list of achievements. Save your base resume.

- **One opening** · Select a job and choose **Tailor resume**. You can also choose **Paste listing** for a job from another site.
- **A group of openings** · Search for a specific title in **Find jobs**, for example `Game Designer` or `Software Engineer`. Use **Market → Tailor one page** to prioritize skills mentioned in multiple filtered listings. Add terms such as specialist tools under **Filters**.
- **Review and export** · Compare the draft with your original, check the terms, inspect omitted lines and edit the result. Use **Download PDF** for the entire A4 document or **Download TXT** for editable text.

Under **PDF appearance**, choose Editorial, Classic or Minimal, then Arial, Georgia or Segoe UI and one of four section colors. The order selector can place education or work first. Auto looks for dates near the current year or ongoing study. Turn off the role line to skip inserting a new headline. Both the base editor and tailored drafts render a local image of the actual PDF after a short typing pause. The zoom control enlarges the page. Longer documents continue onto additional pages in the same pane. Select **Check resume before applying** to inspect text extraction as well. Save or export manual edits before closing the editor. A new draft starts with your equipped resume, or the main resume by default. Selecting a short revision can omit useful experience. Switch back to the main resume to recover that context.

![Live one-page PDF and weighted evidence in the resume editor](evidence.png)

The editor compares the source document with the current draft. A job title term weighs 5, an explicit requirement 4, an ordinary mention 2 and a preference 1. Repetition inside a job earns no extra points. For a group of openings, term weights follow posting frequency. The strongest 80 terms are considered. The matcher recognizes bilingual role names, activities and explicit alternative requirements such as “Blender or Maya”. One supported choice can satisfy the group. A related tool may be highlighted under its own name, without claiming a direct match. Current enrollment requirements are flagged separately for review.

The same scoring rules apply to search and the editor. Search compares existing text. The editor measures the actual draft, which can change as the document fits on one page.

| Criterion | Points per recognized term |
| --- | ---: |
| Present in the resume | 55 |
| Supported by a work or project example, credential or language level | 25 |
| In the first three examples or a documented credential or language level | 10 |
| In the summary or first five recognized skills | 10 |

The score is the weighted average across requirements. The generated headline and repeated mentions earn no extra points. Expand **How the score works** to check source excerpts. The four gauges show how much of the weighted demand meets each criterion. If a goal exceeds the share of supported requirements, the editor shows the gap. Text parsing can miss context or negation. Always review the examples.

### Choose an optimization strategy

Open **Resume → Optimizer**. Set a target from 1 to 100% (initially 85%). A manual draft remains available below target.

![Local optimizer with the target set to 94 percent](optimizer.png)

**Automatic** uses an explicitly equipped revision as the starting document. Otherwise it shortlists up to six distinct sources from the main resume and compatible saved or downloaded copies. The name and main email, when present, must match. Sources with more supported requirements rank first. Each gets a rewritten draft. The optimizer tries a focused alternative if the draft misses the score target or improves by less than 30 percentage points, up to 100%. This is a search objective. Unsupported requirements can keep the goal out of reach. The editor distinguishes percentage points from relative improvement. A move from 40% to 60% is a gain of 20 points and 50% relative to the initial value. Zero has no relative baseline. **Maximum focus** compares both edits even after reaching the target. Focused editing can shorten a summary, promote a relevant project and remove repetitive bullet points while keeping achievements with their original employer. JobHack keeps the highest-scoring valid page. Open the trial list for the actual scores.

The writer checks the selected document, the main resume, compatible authored revisions, equipped entries, profile skills and short project descriptions from the active career's workbench. Use only public-facing descriptions in portfolio projects. A work example can return to a selected resume when its full role heading and dates match. Search keywords, fictional training content and XP never establish professional experience. Removing a declared skill leaves past copies untouched. Check saved versions if you want to remove a claim from all sources.

**Equipped only** uses the selected source with the same fallback. **Standard edit** makes a single lighter pass. Use **Craft a resume** in a listing to override equipment for just that draft. None of these actions changes the main resume or an approved plan.

JobHack selects existing achievements and ranks bullet points within their original roles. It uses local rules and a bilingual vocabulary. It does not translate the original resume, verify credentials or infer years of experience. Check that every statement is accurate. Keyword overlap measures shared terms. It cannot predict hiring probability. The PDF check uses a local parser to verify the text in reading order across every page. No check can guarantee acceptance by every applicant tracking system.

## Recover a resume for a specific job

**Tailor resume** and **Market → Tailor one page** automatically collect the first generated PDF. Use **Save version** or download the PDF to keep your edits. The text, PDF bytes, chosen typography, date, title and company are retained together. Repeat saves of an unchanged draft reuse its latest revision. Role-wide versions are grouped under their target role.

Choose **Resume history** from a job or the Resume tab. **Original PDF** verifies the stored checksum and downloads the exact file. **Edit a copy** starts another draft without touching the old version or the base resume. Deleting one revision leaves delivery deduplication in place. You can reuse PDFs saved in version 0.10. Drafts discarded before automatic collection cannot be recovered.

![Live one-page preview beside a fictional draft](studio.png)

## Compare your resume collection

Open **Collection** from search, your profile or the resume editor. The main resume is featured at the top. Each collected document has a number, terms, an original PDF and an editable copy. The collection groups identical PDFs for the same job. Full history retains individual delivery records.

![Main resume and two collected versions on a sample profile](collection.png)

Use **Search with** to equip one document. Open **Affinity** for the main-only or best-in-collection modes and a minimum percentage. A positive minimum hides unscored listings. The choice survives a restart. **Compare resumes** ranks your documents against a single posting. The bars show affinity with the same equipped items applied to each document. A separate coverage percentage counts unique terms. The comparison shows where evidence got stronger or weaker relative to your main document. A suggested switch shows the gain over your current choice. A generated target headline alone cannot earn a match.

In this fictional profile, a focused draft improves affinity from 85% to 87% with the same 83% coverage. An edit documenting experience with a sixth tool raises affinity to 94% and coverage to 100%. Reformatting the same evidence can leave a score unchanged. This score cannot predict a hiring decision. Always verify the experience before applying.

![A comparison showing an extra term and a 17 percentage point difference](comparison.png)

Use **Equipped PDF** inside the job to download a chosen version. Equipping a document leaves the main resume and all approved email settings unchanged.

## Optional browser assistant

1. Keep the extracted **extension** folder beside JobHack.exe. Open the extensions manager in [Microsoft Edge](https://learn.microsoft.com/en-us/microsoft-edge/extensions/getting-started/extension-sideloading) or Chrome. Enable **Developer mode**, select **Load unpacked** and choose that folder.
2. On the running JobHack tab, click the extension and **Connect tab**. **Contact card** opens a draft from the main resume. Review the name, phone, links and summary. Open the extension again and choose **Read card**. Nonempty values replace the matching fields in the popup for review. Alternatively use **Search tools → Form assistant** to copy the reviewed card via the system clipboard and paste it into **My answers → Paste from JobHack**. You can also enter answers by hand.
3. **Save locally** is optional. It stores answers without encryption in that browser profile. To remove them use **Erase** in the extension. Resetting the desktop app leaves this separate browser data in place.
4. On a trusted HTTPS form, select **Scan this page**. Review the domain, labels and values. Check the fields you want and choose **Fill selected fields**. The site can read those values as soon as they are filled. Attach the correct PDF and review the application yourself before submitting.

The separate extension ZIP can also be extracted anywhere you keep the folder. Choose the folder containing manifest.json. If upgrading an unpacked extension, replace its files and reload it in the browser extensions manager. Reconnect the app tab. The paired shortcuts work in the same browser profile. **Open JobHack** focuses the current app. **Autopilot** shows whether sending is enabled in the plan and opens its controls. Edit rules, simulate or approve delivery in the app itself. On an HTTPS job page, highlight up to 50,000 characters and choose **Clip selected listing**. Check the page title and company and verify the link before analysis. The selection shortcut strips query parameters and fragments. Full import keeps a short list of public job ID parameters. Verify the public link on sites that use other parameters. The first 50,000 characters fit the local editor. Longer imports show a warning.

**Disconnect** clears the pairing. After a one-time connection, reloading the local app or launching it again in the same browser profile reconnects Fill. The desktop stores a separate random pairing key and the extension ID outside portable backups. Fill keeps the key in browser storage and uses a local [Chrome message channel](https://developer.chrome.com/docs/extensions/develop/concepts/messaging) restricted to loopback pages. It does not store the desktop launch token or request permanent website access. The extension uses [temporary access to the current tab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) and scripting. It recognizes common Portuguese and English labels for basic contact details, state, area, school, profile links and a professional summary in visible, empty text fields. Embedded frames, unusual controls, file attachments, declarations and submission remain manual.

## Find game jobs

1. Choose **Game development** in the career selector or mix in a game specialty. Select **Game jobs** under the search box. Choose programming, Unity, Godot, Unreal, design, QA or art and audio. You can also type a role such as `Desenvolvedor Unity`, `Programador de jogos` or `Godot Developer`. The first search checks the game sources if the last check was more than six hours ago. **Refresh studios** checks them on demand.
2. Keep your current location or select **Brazil**, **Brazil + LATAM + worldwide remote** or **All countries**. A worldwide search can include local roles abroad. Confirm location, employment terms and permission to work with the employer. Existing pay, seniority and work-mode filters still apply.
3. Check the reason for each result. A match may come from a title, description, related studio role or filtered feed. Select **Title or description only** to hide the last two groups. Use **Previous search** to restore the search you started from.

![Game job shortcuts with fictional sample listings](games.png)

The game index covers 34 employer boards and eight feeds, including five keyword or location queries on [GameJobs.co](https://gamejobs.co/faq). Other sources include [67 Bits](https://www.67bits.com/careers), [Work With Indies](https://www.workwithindies.com/), [Remote Game Jobs](https://remotegamejobs.com/) and [Remote First Jobs](https://remotefirstjobs.com/jobs/game-development). The catalog counts feeds separately. Multiple feeds may point to the same role. JobHack groups duplicate previews and checks the Work With Indies feed against the current board.

**Preview** indicates a partial record. A feed keyword alone contributes no evidence to the match score. Records with a title and no description have no percentage. **Freelance pool** marks an open application for potential projects. Check the original posting before acting, especially for older entries and missing dates. The date a feed was updated may differ from the posting date.

The game search stores additional listings on this device without changing the connected boards or the approved mail plan. Those extra results stay out of automatic email delivery. Connecting a board separately in **Job sources** pauses automatic delivery for review. Feed previews are excluded from application and outreach emails.

## Search and track

**Job sources → Browse sources** offers 172 sources across Gupy, Greenhouse, Lever, Ashby, Workable, public GitHub communities, studio sites and RSS/Atom feeds. Filter by name, region, games or provider. You can also add individual boards using Gupy, Greenhouse, Lever, Ashby and Workable identifiers. For example, use `linear` for jobs.ashbyhq.com/linear. Connect only sources you need. Public feeds can change, rate-limit or close. Failed refreshes flag cached listings as stale. Existing profiles can add new boards from this catalog.

Search titles are alternatives separated by commas. **Require all** applies to the full posting. City searches can include remote work in Brazil unless restricted. Salary filters are designed for monthly fixed pay quoted in Brazilian reais. Unclear periods, currencies and contracts require verification. **My jobs** tracks stage, notes and follow-up dates. **Reports** retains the last 50 runs. Use the original posting to confirm requirements and availability.

**Brazilian employers** covers education, health and science, law, retail and services, industry and logistics. Example public pages include [PUCPR](https://pucpr.gupy.io/), [Mattos Filho](https://mattosfilho.gupy.io/) and [WEG](https://weg.gupy.io/). Add other employers by their Gupy subdomain. JobHack reads titles and locations first. Open a listing or use **Read up to 8** to fetch the description and apply detailed filters. The pending count includes candidates awaiting those filters. Index entries have no match score. Check eligibility and submit on the official portal.

## Keep a daily shortlist

- Save distinct searches such as Game Designer and Software Engineer. Opening a saved search changes the current filters. The scheduled plan only changes when you save it in Autopilot.
- Enable **Include related English and Portuguese titles** for selected role families. For instance, Game Designer can match Designer de Jogos. The app shows the alternative phrase. Specific titles that include a stack or seniority are not expanded automatically.
- **Found today** means first seen on this computer today. The separate posting date filter excludes jobs with unknown dates. You can also exclude companies, hide tracked jobs and set a minimum affinity.
- Open a job and choose **Compare resume and job excerpts** to inspect the context for each term. Review possible negations and qualifications. **Check resume before applying** tests the PDF and shows what the local parser extracted. It can also flag repeated bullets, missing contact details and long passages.
- Use **Track** to set a follow-up date. **Follow-ups due** shows open tasks for today and earlier dates.

## Introductions with approval

Open a posting and select **First contact**. Search for recruiting staff, a team lead or the company, check the affiliation, then choose a purpose and an optional supporting line from your resume. Edit the result before copying it. The links open LinkedIn searches. They do not verify individual profiles or send messages.

1. Under **Autopilot**, save your signature, sender, SMTP server (implicit TLS on port 465), an app password and the exact recipient domains you trust. Use a dedicated credential. Leave automatic applications off if you only want introductions.
2. Open **Outreach**. JobHack checks matching listings for public recruiting addresses. It may also use a generic recruiting inbox published on the same employer board. Check each source and verify that the address is suitable for an introduction.
3. Edit and select the emails you want, review each recipient, subject and body, then choose **Approve and send**. Each message goes to one recipient without attachments. Scheduled runs never send these introductions.

Outreach requires at least two shared terms and the saved match threshold. The separate daily outreach cap is the smaller of 10 and the configured application cap. JobHack records each address before transmission. On an error it stops the batch. Check uncertain deliveries in your mail account. If no suitable address was published, use the job's **Find the team** link manually. JobHack does not guess private addresses or send LinkedIn messages.

## Optional application schedule

Set job titles and a location, save your resume and configure **Autopilot**. Choose a daily, weekly or hourly schedule. Save the plan and simulate it first. The plan saves a snapshot of your filters and message language. Keep the executable in place and stay signed in to Windows with the PC on. Save the plan again after moving or upgrading the executable.

**Autopilot → Review queue** groups the last search under your saved plan into eligible email applications, portal links and other results. Preview the planned text and review the reasons. The portal group lets you prepare the document and open the employer's site. Portal forms and LinkedIn submissions remain manual.

For a batch, enable and authorize the plan, use manual frequency if you want to choose each batch yourself, select addresses and confirm the recipient list. Before dispatch the app refreshes listings, checks eligibility again, skips changed selections and observes the daily cap. Scheduled delivery applies to all eligible matches under the saved rules. A one-time selection does not narrow the schedule.

**Prepare a set of PDFs** creates local drafts for the listings you select, from your current equipment. It works with sending disabled. This is useful for preparing manual applications to portals.

**Optimize each application** adds two separate checks. First, JobHack tests the main resume (or an explicitly authorized language base) against a minimum (initially 30% in the app). Eligible email listings above or at this minimum can use the selected versions and confirmed items. The winning PDF must reach the plan target (initially 50% in the app), have two distinct matches and include at least one contextual example. Below-target results stay in review. A search minimum does not override these two checks. Pay, location, source, delivery and contact rules still apply.

The plan captures the main resume, up to 100 explicitly selected revisions, the declared profile skills shown at save time, equipment, filters and style. Unselected workbench projects are excluded from scheduled delivery. Changes to the declarations do not update a saved approval. Save again to adopt new settings. Plans saved before 0.16 do not acquire profile declarations automatically. Only the top six distinct sources including the main resume reach PDF testing. Additions to your collection stay outside the authorization until you select them and save again. Removing an approved version pauses sending. Simulate first and check previews. No plan sends portal applications.

With optimization off, **Use the final PDF and its evidence for screening** is optional and takes precedence over both older attachment options. Saving the plan captures the source revision, confirmed equipped entries and style. Later changes to your equipment only affect the plan when you save it again. The pilot keeps the role, location, salary, source, email and domain rules. It applies the minimum match and plan thresholds to the tailored document, requires two distinct matches and at least one with supporting context, and verifies the text of every page. Review a simulation and the attachment preview before authorizing delivery.

With both screening options off, **Add the posting’s skills to the original PDF** keeps the saved text and appends the recognized posting skills. Clear this option and leave tailoring off to keep the original list. Existing delivery authorizations keep their original attachment settings. A manual draft never silently changes a scheduled application. An email attempt archives the exact attachment before transmission. Verify uncertain deliveries in your sent mail before taking any action. The app does not automatically retry them.

Automatic applications require separate authorization and a clear instruction to send a resume by email to one allowed domain. Forms and special instructions require manual review. Inspect the preview before authorizing. Enabling **Tailor a PDF for each application** takes priority over bullet reordering. Saving a resume or connecting sources pauses automatic applications until you authorize them again. An accepted SMTP request does not prove receipt or review.

## Privacy

### Encrypted character backup

Open **Profile → Backup & restore**, enter a unique passphrase of at least 12 characters twice and download the .jhs file. Keep it separate from the passphrase. Lost passphrases cannot be recovered. Only open files you created. To move PCs, close other running copies, choose your file on the new PC and preview the character count, XP and PDF count. Confirm once you are ready to replace this collection.

The profile backup includes characters, XP, attempts, practice notes, appearance, equipment, resumes, PDF history, saved searches and workbench entries. Include the workspace to also replace cached listings, application tracking, outcomes, alerts and reports. Both modes merge duplicate protection and disable email delivery. Connected sources, browser answers, SMTP credentials and schedules stay on the destination PC. The app writes an encrypted undo file with the same passphrase. The maximum compressed file size is 128 MiB.

### Local storage

Data lives under `%LOCALAPPDATA%\JobHackPreview021`. The local SQLite database includes resume text, archived application PDFs, settings, job content, notes and activity. Removing a base resume does not erase saved versions. Delete versions individually or use the full reset. Windows DPAPI additionally protects the SMTP credential. Your Windows account protects the other data. Job searches request public feeds and match locally. Opening an external link or sending an email shares data with that destination. Verify domains and avoid payment requests. **Privacy → Erase local data** also removes the schedule and deduplication history. Files you exported remain where you saved them.

Do not post real resumes, logs, account information or screenshots of your profile in issues.

## Build and test

Use Windows x64 and Python 3.14. Run these commands at the root of a source checkout.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
.\build.ps1 -Python .\.venv\Scripts\python.exe
```

The build creates `dist\JobHack.exe` and `dist\extension`. Tests use temporary profiles and simulated mail delivery.

Optional browser test on Windows with Microsoft Edge installed. Run `python tests/check_ui.py` from the repository root. It uses a disposable database with fictional jobs, exercises both languages and checks the download flow. Use `python -m playwright install chromium` and `python tests/check_fill.py` for the extension fixture. Playwright is not required by the app.

Run `node tests/questions.cjs` to check both language versions for answer-length bias. Run `node tests/fields.cjs` for the career packs. The application itself runs without Node.

Read the [automation guide](AUTOMATION.pt-BR.md), [release checklist](CHECKS.md), [visual design and evidence](DESIGN.md), [solo development roadmap](ROADMAP.md), [product research](RESEARCH.md), [original research notes in Portuguese](RESEARCH.pt-BR.md) and [third-party notices](THIRD_PARTY_NOTICES.txt).
