# JobPilot Local

Find jobs, build a one-page resume for a role or a single posting, and review introductions to hiring teams. JobPilot runs on your own Windows PC. The interface is available in English and Brazilian Portuguese.

**Free to download and use.** No JobPilot account, cloud AI subscription or API key is needed. Public listings need internet access. Optional email delivery uses your existing SMTP account.

![JobPilot search results for three fictional game design roles](preview.png)

## Download for Windows x64

1. Open **Releases** on this repository. Under the latest release, download **JobPilot-Windows-x64.zip** from **Assets**. The source archives do not contain the executable.
2. Extract the entire ZIP into a permanent folder and open **JobPilot.exe**. This pilot build is unsigned. Check the SHA-256 digest in the release notes before running it.
3. The app opens in your default browser on a private loopback address. Keep the link private. Use **Português** in the sidebar to switch languages. On narrow screens open the menu first.
4. A new profile starts with 25 connected sources, a Brazil location filter and no scheduled tasks or sending permissions. Clear the location to explore worldwide. Existing profiles keep their sources.

## Make a one-page resume

Open **Resume** and import a text-selectable PDF (up to 20 pages), DOCX or UTF-8 TXT, up to 6 MB, or paste the text. Put your name first and your contact details immediately below it. Check extracted dates and line breaks. Use familiar headings such as Experience, Projects, Skills and Education. Keep a job title, employer and dates together above each list of achievements. Save your base resume.

- **One opening** · Select a job and choose **Tailor resume**. You can also choose **Paste listing** for a job from another site.
- **A group of openings** · Search for a specific title in **Find jobs**, for example `Game Designer` or `Software Engineer`. Use **Market → Tailor one page** to prioritize skills mentioned in multiple filtered listings. Add terms such as specialist tools under **Filters**.
- **Review and export** · Compare the draft with your original, check the terms, inspect omitted lines and edit the result. Use **Download PDF** for an A4 page or **Download TXT** for editable text. A manual edit that overflows the page blocks PDF export. Shorten it or generate another draft.

JobPilot selects existing achievements and ranks bullet points within their original roles. It uses local rules and a bilingual vocabulary. It does not translate the original resume, verify credentials or infer years of experience. Check that every statement is accurate. Keyword overlap measures shared terms, not hiring probability. The PDF check verifies one page and readable text in order using a local parser. No check can guarantee acceptance by every applicant tracking system.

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
2. Open **Outreach**. JobPilot checks matching listings for public recruiting addresses. It may also use a generic recruiting inbox published on the same employer board. Check each source and verify that the address is suitable for an introduction.
3. Edit and select the emails you want, review each recipient, subject and body, then choose **Approve and send**. Each message goes to one recipient without attachments. Scheduled runs never send these introductions.

Outreach requires at least two shared terms and the saved match threshold. The separate daily outreach cap is the smaller of 10 and the configured application cap. JobPilot records each address before transmission. On an error it stops the batch. Check uncertain deliveries in your mail account. If no suitable address was published, use the job's **Find the team** link manually. JobPilot does not guess private addresses or send LinkedIn messages.

## Optional application schedule

Set job titles and a location, save your resume and configure **Autopilot**. Choose a daily, weekly or hourly schedule. Save the plan and simulate it first. The plan saves a snapshot of your filters and message language. Keep the executable in place and stay signed in to Windows with the PC on. Save the plan again after moving or upgrading the executable.

Automatic applications require separate authorization and a clear instruction to send a resume by email to one allowed domain. Forms and special instructions require manual review. Inspect the preview before authorizing. Enabling **Tailor a one-page PDF for each application** takes priority over bullet reordering. Saving a resume or connecting sources pauses automatic applications until you authorize them again. An accepted SMTP request does not prove receipt or review.

## Privacy

Data lives under `%LOCALAPPDATA%\JobPilotLocal`. The local SQLite database includes resume text, settings, job content, notes and activity. Windows DPAPI additionally protects the SMTP credential. Your Windows account protects the other data. Job searches request public feeds and match locally. Opening an external link or sending an email shares data with that destination. Verify domains and avoid payment requests. **Privacy → Erase local data** also removes the schedule and deduplication history. Files you exported remain where you saved them.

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

The build creates `dist\JobPilot.exe`. Tests use temporary profiles and simulated mail delivery.

Read the [design notes](RESEARCH.md), [original research notes in Portuguese](RESEARCH.pt-BR.md) and [third-party notices](THIRD_PARTY_NOTICES.txt).
