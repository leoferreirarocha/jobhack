# JobHack · 0.10.0 beta

**Job hunting that feels like a cheat code.**

Find jobs, build a one-page resume for a role or a single posting, and review introductions to hiring teams. JobHack runs on your own Windows PC. The interface is available in English and Brazilian Portuguese.

**Free to download and use.** No JobHack account, cloud AI subscription or API key is needed. Public listings need internet access. Optional email delivery uses your existing SMTP account.

![JobHack search results for three fictional game design roles](preview.png)

## Download for Windows x64

1. Open **Releases** on this repository. Under the latest release, download **JobHack-Windows-x64.zip** from **Assets**. The source archives do not contain the executable.
2. Extract the entire ZIP into a permanent folder and open **JobHack.exe**. This beta build is unsigned. Check the SHA-256 digest in the release notes before running it.
3. The app opens in your default browser on a private loopback address. Keep the link private. Use the settings gear or **Português** in the footer to switch languages. On small screens use the menu at the top.
4. A new profile starts with 25 connected sources, a Brazil location filter and no scheduled tasks or sending permissions. Clear the location to explore worldwide. Existing profiles keep their sources.

**Upgrading from JobPilot Local** · JobHack uses the same local database and Windows task name. Quit your previous copy before switching. Version numbers restart at 0.9.0 while the product is in beta. The older 1.x downloads belong to JobPilot. A scheduled task keeps pointing at the previous executable until you save the plan again.

## A first session in five steps

1. Open **Resume**. Add your base resume and save it locally.
2. Under **Find jobs**, enter a title and a location. Save a search you would like to repeat.
3. Open a match. Compare excerpts before deciding whether a shared keyword is relevant.
4. Tailor a draft, review the actual PDF, then use the original posting to apply.
5. Return to **My jobs** to record the outcome and schedule a follow-up.

No game activity, score or level is required to use any job tool. The settings gear switches between dark and light, turns off the game interface and controls sound, motion and reward shake. New profiles use dark mode with the game, motion, sound and short shake effects enabled. Sound starts after an interaction. Existing preferences and system reduced motion are respected. Select your avatar to choose a character, practice a three-round interview challenge or see daily goals. Each activity earns XP once per local day. Every 100 XP adds a level. Skipping days is fine. The game profile stays out of exported documents and email.

### Explore Career City

Use **Explore city** to rotate the WebGL skyline. Drag, press the arrow keys, select a numbered tower, or scroll through the mission chapters. On small screens use the three numbered tabs. When WebGL is unavailable the map becomes a still scene with the same mission controls.

| District | Finish these tasks on the same local day | Bonus |
| --- | --- | --- |
| Signal Hill | Save a search and bookmark a job | 15 XP |
| The Printworks | Tailor a draft, run the PDF check and save a version for a job | 30 XP |
| Sky Arena | Complete the interview duel perfectly and schedule a follow-up | 25 XP |

Open **Inventory** to equip unlocked accessories. A perfect practice match earns a crown. Saved jobs unlock an orbit, saved versions unlock wings, The Printworks unlocks a star and level 3 unlocks a comet. Inventory unlocks are permanent for the current profile. There is no penalty for a wrong answer or a missed day. You can complete all three missions without emailing anyone.

![Interactive WebGL map of three job-search missions](city.png)

## Make a one-page resume

Open **Resume** and import a text-selectable PDF (up to 20 pages), DOCX or UTF-8 TXT, up to 6 MB, or paste the text. Put your name first and your contact details immediately below it. Check extracted dates and line breaks. Use familiar headings such as Experience, Projects, Skills and Education. Keep a job title, employer and dates together above each list of achievements. Save your base resume.

- **One opening** · Select a job and choose **Tailor resume**. You can also choose **Paste listing** for a job from another site.
- **A group of openings** · Search for a specific title in **Find jobs**, for example `Game Designer` or `Software Engineer`. Use **Market → Tailor one page** to prioritize skills mentioned in multiple filtered listings. Add terms such as specialist tools under **Filters**.
- **Review and export** · Compare the draft with your original, check the terms, inspect omitted lines and edit the result. Use **Download PDF** for an A4 page or **Download TXT** for editable text. A manual edit that overflows the page blocks PDF export. Shorten it or generate another draft.

Under **PDF appearance**, choose Arial, Georgia or Segoe UI and one of four section colors. The order selector can place education or work first. Auto looks for dates near the current year or ongoing study. Turn off the role line to skip inserting a new headline. Both the base editor and tailored drafts render a local image of the actual PDF after a short typing pause. The zoom control enlarges the page. If a document overflows, the previous image is hidden and an explanation replaces it. Select **Check resume before applying** to inspect text extraction as well. Export edited drafts before closing them. A new draft always starts from the saved base resume.

JobHack selects existing achievements and ranks bullet points within their original roles. It uses local rules and a bilingual vocabulary. It does not translate the original resume, verify credentials or infer years of experience. Check that every statement is accurate. Keyword overlap measures shared terms, not hiring probability. The PDF check verifies one page and readable text in order using a local parser. No check can guarantee acceptance by every applicant tracking system.

## Recover a resume for a specific job

Open **Tailor resume** in a listing. **Save version** stores a private revision. Downloading a job-specific PDF also archives it. The text, PDF bytes, chosen typography, date, title and company are retained together. Repeat saves of an unchanged draft reuse its latest revision. A role-wide draft has no single employer and is not added to a job history.

Choose **Resume history** from a job or the Resume tab. **Original PDF** verifies the stored checksum and downloads the exact file. **Edit a copy** starts another draft without touching the old version or the base resume. Deleting one revision leaves delivery deduplication in place. The history starts with this release. Earlier attachments cannot be recovered retroactively.

![Live one-page preview beside a fictional draft](studio.png)

## Search and track

**Job sources → Browse sources** offers 90 boards across Greenhouse, Lever, Ashby and public GitHub communities. Filter by name, region, games or provider. You can also add individual boards using Greenhouse, Lever, Ashby and Workable identifiers. For example, use `linear` for jobs.ashbyhq.com/linear. Connect only sources you need. Public feeds can change, rate-limit or close. Failed refreshes flag cached listings as stale. Existing profiles can add new boards from this catalog.

Search titles are alternatives separated by commas. **Require all** applies to the full posting. City searches can include remote work in Brazil unless restricted. Salary filters are designed for monthly fixed pay quoted in Brazilian reais. Unclear periods, currencies and contracts require verification. **My jobs** tracks stage, notes and follow-up dates. **Reports** retains the last 50 runs. Use the original posting to confirm requirements and availability.

## Keep a daily shortlist

- Save distinct searches such as Game Designer and Software Engineer. Opening a saved search changes the current filters. The scheduled plan only changes when you save it in Autopilot.
- Enable **Include related English and Portuguese titles** for selected role families. For instance, Game Designer can match Designer de Jogos. The app shows the alternative phrase. Specific titles that include a stack or seniority are not expanded automatically.
- **Found today** means first seen on this computer today. The separate posting date filter excludes jobs with unknown dates. You can also exclude companies, hide tracked jobs and set a minimum percentage of common terms.
- Open a job and choose **Compare resume and job excerpts** to inspect the context for each term. Review possible negations and qualifications. **Check resume before applying** tests the PDF and shows what the local parser extracted. It can also flag repeated bullets, missing contact details and long passages.
- Use **Track** to set a follow-up date. **Follow-ups due** shows open tasks for today and earlier dates.

## Introductions with approval

1. Under **Autopilot**, save your signature, sender, SMTP server (implicit TLS on port 465), an app password and the exact recipient domains you trust. Use a dedicated credential. Leave automatic applications off if you only want introductions.
2. Open **Outreach**. JobHack checks matching listings for public recruiting addresses. It may also use a generic recruiting inbox published on the same employer board. Check each source and verify that the address is suitable for an introduction.
3. Edit and select the emails you want, review each recipient, subject and body, then choose **Approve and send**. Each message goes to one recipient without attachments. Scheduled runs never send these introductions.

Outreach requires at least two shared terms and the saved match threshold. The separate daily outreach cap is the smaller of 10 and the configured application cap. JobHack records each address before transmission. On an error it stops the batch. Check uncertain deliveries in your mail account. If no suitable address was published, use the job's **Find the team** link manually. JobHack does not guess private addresses or send LinkedIn messages.

## Optional application schedule

Set job titles and a location, save your resume and configure **Autopilot**. Choose a daily, weekly or hourly schedule. Save the plan and simulate it first. The plan saves a snapshot of your filters and message language. Keep the executable in place and stay signed in to Windows with the PC on. Save the plan again after moving or upgrading the executable.

**Autopilot → Review queue** groups the last search under your saved plan into eligible email applications, portal links and other results. Preview the planned text and review the reasons. The portal group lets you prepare the document and open the employer's site. Portal forms and LinkedIn submissions remain manual.

For a batch, enable and authorize the plan, use manual frequency if you want to choose each batch yourself, select addresses and confirm the recipient list. Before dispatch the app refreshes listings, checks eligibility again, skips changed selections and observes the daily cap. Scheduled delivery applies to all eligible matches under the saved rules. A one-time selection does not narrow the schedule.

The scheduled attachment is generated from the saved base and plan. A manual draft never silently changes a scheduled application. An email attempt archives the exact attachment before transmission. Verify uncertain deliveries in your sent mail before taking any action. The app does not automatically retry them.

Automatic applications require separate authorization and a clear instruction to send a resume by email to one allowed domain. Forms and special instructions require manual review. Inspect the preview before authorizing. Enabling **Tailor a one-page PDF for each application** takes priority over bullet reordering. Saving a resume or connecting sources pauses automatic applications until you authorize them again. An accepted SMTP request does not prove receipt or review.

## Privacy

Data lives under `%LOCALAPPDATA%\JobPilotLocal`. The local SQLite database includes resume text, archived application PDFs, settings, job content, notes and activity. Removing a base resume does not erase saved versions. Delete versions individually or use the full reset. Windows DPAPI additionally protects the SMTP credential. Your Windows account protects the other data. Job searches request public feeds and match locally. Opening an external link or sending an email shares data with that destination. Verify domains and avoid payment requests. **Privacy → Erase local data** also removes the schedule and deduplication history. Files you exported remain where you saved them.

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

The build creates `dist\JobHack.exe`. Tests use temporary profiles and simulated mail delivery.

Optional browser test on Windows with Microsoft Edge installed. Install Playwright in the same development environment and run `python tests/check_ui.py` from the repository root. It uses a disposable database with fictional jobs, exercises both languages and checks the download flow. Playwright is not required by the app.

Read the [release checklist](CHECKS.md), [visual design and evidence](DESIGN.md), [solo development roadmap](ROADMAP.md), [product research](RESEARCH.md), [original research notes in Portuguese](RESEARCH.pt-BR.md) and [third-party notices](THIRD_PARTY_NOTICES.txt).
