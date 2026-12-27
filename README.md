# JobHack

**Job hunting that feels like a cheat code.**

JobHack is a free Windows app that covers the whole job search: it finds openings, writes a resume for each one, fills in and submits applications under rules you authorize, and keeps track of every answer. It runs on your own PC, in English and Brazilian Portuguese. There is no JobHack account, cloud AI subscription or API key.

![Search results with fictional listings](preview.png)

## What it does

| | |
| --- | --- |
| **[Find jobs](#find-jobs)** | 172 sources, imported links, game jobs, saved searches and alerts |
| **[Resume](#resume)** | A PDF for each job, a match score with its evidence, and a collection of versions |
| **[Autopilot](#autopilot)** | Continuous applications on employer portals, with your answers, pace limits and receipts |
| **[Application profile](#application-profile)** | The facts, preferences and rules used to answer forms |
| **[Answers and daily summary](#answers-and-daily-summary)** | Interviews and refusals recognized in your email, a portal check and one Windows notification a day |
| **[JobHack Fill](#jobhack-fill)** | A browser extension that imports jobs, answers forms and attaches the resume |
| **[Outreach](#outreach)** | Introductions to recruiting contacts, each approved by you |
| **[My jobs and Market](#track-and-learn)** | Stages, follow-ups, interview rates and the skills employers mention |
| **[Career game](#career-game)** | Optional levels, interview practice and a 3D city |

## Install

You need Windows x64 and Chrome or Microsoft Edge.

1. Download **JobHack-Setup.exe** from the [published releases](https://github.com/leoferreirarocha/jobhack/releases) and open it. It installs for your Windows user, without administrator rights. A release without that file is older than the installer: [build it](#build-and-test) from this repository or use the ZIP with JobHack.exe.
2. JobHack opens in your browser on a private localhost address. Do not share that link.
3. Use the footer to switch languages and the gear for theme, sound, motion and the game interface.

Until the project has a signing certificate, Windows shows a warning the first time you open the installer. **More info → Run anyway** continues.

**Updates.** JobHack looks at the public releases once a day and shows a line at the top when there is a new version. **Update now** downloads the installer, checks its size and SHA-256 against the release, saves a copy of your data, installs and opens again. A signed copy accepts only updates signed by the same publisher. An application being sent is finished first. You can turn the daily check off in the settings.

A new profile starts with 40 connected sources and Brazil as the location. Nothing is scheduled or sent. If JobHack finds data from the edition that used the `JobPilotLocal` folder, it starts from a copy of it with sending and schedules turned off. The original folder is left as it was.

## First session

A new profile opens in a guide with four steps. You can leave it at any point and continue later from **Applications → Step by step**.

1. **Resume** · choose a PDF, DOCX or TXT, or paste the text, and check it.
2. **Profile** · confirm what was read from the resume and answer what only you can, such as work authorization.
3. **Rules** · choose what JobHack may answer alone and authorize it.
4. **Pilot** · type a title and a location, choose how many applications to try and start. Each one waits for your authorization.

![The first step of the guide](guide.png)

The menu has four places: **Jobs**, **Resume**, **Applications** and **Profile**. The tabs inside each one hold the rest, such as the market, the sources, your tracked jobs, contacts and reports.

## Find jobs

- **Sources.** Browse 172 public sources on Gupy, Greenhouse, Lever, Ashby, Workable, GitHub communities, studio sites and RSS or Atom feeds. Add any board by its identifier or address in **Jobs → Sources**.
- **Add job.** Paste a public link and choose **Import job**. JobHack reads structured postings and plain HTML. For pages that need a login or JavaScript, use JobHack Fill or paste the text.
- **Filters.** Title alternatives, location, work model, level, contract, pay, posting date, excluded companies, required terms and minimum affinity. Related English and Portuguese titles are optional.
- **Remote from Brazil** puts jobs that mention Brazil first. It does not confirm work authorization.
- **Game jobs** adds 34 studio boards and eight feeds, with shortcuts for programming, Unity, Godot, Unreal, design, QA, art and audio.
- **Alerts** shows changes, possible closures and follow-ups. A source that fails is marked and never closes a job by itself.

Inside a job, use ← and → to move through the results. The page shows the match, the original description, team links and interview preparation.

![Requirements, description and resume choice in a fictional listing](reader.png)

Salary filters are meant for monthly pay in Brazilian reais. Always confirm requirements and availability on the original page.

## Resume

Put your name first and your contact details right below it. Use familiar headings such as Experience, Projects, Skills and Education.

- **Adjust skills** adds the skills recognized in the posting to the end of your resume. **Reorganize resume** also rewrites the summary and selects the most relevant work and projects.
- **Market → Tailor one page** writes a resume for a type of job, using the skills most requested in your current results.
- **Live PDF.** Edit the text beside the real page. Choose the template, font, color and section order. **Check resume before applying** tests what a parser reads.
- **Compare changes** shows the source and the current text side by side.
- **Languages.** Keep one base resume per language. The language of a posting can choose the base. JobHack does not translate.
- **Collection.** Every generated PDF is kept with its date, job and company. You can download the exact file, edit a copy, compare versions against a job or delete one.
- **Profile skills** keeps up to 150 skills you can demonstrate, for use in any version.
- **Optimizer** tests compatible versions against a target score and explains what is still missing.

![Live PDF and weighted evidence in the resume editor](evidence.png)

**Review added skills.** The skills list can include terms from the posting that are not in your history. Remove anything you cannot demonstrate before sharing the file.

### Match score

Each requirement has a weight: 5 for the job title, 4 for an explicit requirement, 2 for a mention and 1 for a preference. Each one earns points by the evidence in your resume.

| Criterion | Points |
| --- | ---: |
| Present in the resume | 55 |
| Supported by work, a project, a credential or a language level | 25 |
| In the first three examples or a documented credential | 10 |
| In the summary or first five skills | 10 |

The score measures text. It does not predict hiring.

## Application profile

**Profile** stores what forms ask for: contact, education, work, projects, skills and time of use, languages, preferences, salary by country or contract, availability, goals and open questions. JobHack imports what it can from your resume. You check it and complete the rest.

- **Legal and personal statements**, such as work authorization, disability and consents, are never deduced. JobHack uses only what you saved and encrypts it with your Windows account.
- **Answer rules** define what JobHack may answer alone. Conservative uses documented facts. Balanced also writes texts and applies your defaults. Autonomous answers everything the rules allow. Nothing runs before you authorize the rules.
- **Test a question** shows the answer, its rule and its source before any form is filled.

![Answer rules in the application profile](profile.png)

**Minimum experience.** When a form asks for, say, five years of a tool, you choose between stating only what your dates show and stating the minimum requested. The second choice can claim more than your resume shows. You are responsible for that statement, an employer may verify it, and every receipt marks it as not coming from your history.

## Autopilot

Autopilot lives in **Applications → Send**.

### Automation Center

The Automation Center applies to the jobs of your current search, one at a time, in a browser window of its own. It works with Greenhouse, Lever, Ashby, Workable, Gupy and ordinary employer sites.

![A campaign running with fictional jobs](automation.png)

1. Complete the checklist at the top of the page.
2. Some portals, such as Gupy, only accept applications from an account. Save it once in **Portal accounts** and JobHack signs in by itself whenever the session ends. The password is encrypted with your Windows account. You can also sign in by hand with **Sign in to a portal**.
3. Choose what happens before sending. **Send by itself** submits every complete form. **Pilot** fills in up to 50 forms, alternating the portals, and waits for you to authorize them one by one or all at once.
4. Compare the first results with the portals and your email. Then start a larger campaign.

- **Keep looking.** The campaign can search again every six hours and add new jobs that match the filters you had when you authorized it. You can stop this at any time.
- **Pace.** Intervals apply to each site and platform. A portal that asks for a pause is paused alone.
- **Resume for each job.** The PDF is verified before it is attached. If an answer does not match it, such as an employer, a degree or years of experience, the application waits and shows both side by side.
- **Pending.** Everything that waits for you is in one list, most urgent first: interviews to confirm, sign-ins, applications to authorize, uncertain results and questions.
- **Answers.** Facts come from your profile and resume. Follow-up questions, lists with other wording and new questions are answered from what they share with your history, up to the level of autonomy you chose. In the autonomous mode JobHack also estimates what is missing, and the receipt marks it. Legal and personal statements are never estimated.
- **Your turn.** CAPTCHAs, identity checks and statements only you can make stop only that application. The page stays open: complete it there and JobHack continues, or send it yourself and JobHack records it as sent. Answer a question once and similar applications continue.
- **No repeated submissions.** The attempt is recorded before the click. If the result is unclear, it is marked as uncertain and is never sent again automatically.
- **Storage.** At the end of a round, the PDFs made for it are deleted and their text is kept, so any of them can be rebuilt. You can delete everything or keep the files instead.
- **Receipts.** Each application keeps the PDF, the answers, their sources and the confirmation. Export the report as CSV or JSON.
- **Long runs.** Keep the PC on and signed in. A campaign survives closing the window and continues after a restart, optionally when Windows starts.

LinkedIn, Indeed and Glassdoor are not automated. Portals have their own terms and some restrict automation. Check them before a large campaign.

**Status:** filling was checked on public forms of Greenhouse, Lever, Ashby and Workable with a fictional profile, always stopping before the submission. Sending was tested only on local copies of the forms, and signing in to Gupy with a real account was not tested. The [automation guide in Portuguese](AUTOMATION.pt-BR.md) explains the design, the limits and what has been verified.

### Schedule and email

This part is optional. It uses Windows Task Scheduler to repeat a saved search and can send resumes by email when a posting clearly asks for that.

- Set the signature, sender, SMTP server (TLS on port 465), an app password, the allowed domains and a daily limit of up to 500.
- **Simulate saved plan** shows what would be sent. **Review queue** lets you select a batch.
- Each email attaches your original resume or one adapted to the job.
- **Optimize each application** requires a minimum score for the main resume and a target for the final PDF.
- Skills that came only from a posting hold the email for review unless you allow them.
- Changing the resume or the sources turns sending off until you authorize it again.

"Accepted by SMTP" means your mail server took the message. It does not confirm delivery.

### Answers and daily summary

**Applications → Summary, email and portals** has three optional tools.

- **Daily summary.** One Windows notification at the time you choose, with what was sent, what is pending and new interviews.
- **Answers in your email.** JobHack signs in with an app password and recognizes confirmations, interviews and refusals of the jobs you applied to. The mailbox is opened read-only: nothing is marked, answered or deleted. A clear answer moves the job to its new stage and can be undone. A doubtful one waits for you to confirm it. It works with providers that accept app passwords over IMAP, such as Gmail, Yahoo and iCloud. Outlook.com does not.
- **Portal check.** Opens one job of each portal and checks that the form is still the one JobHack knows. It fills and sends nothing. It runs weekly with the summary, before a campaign when the last check is old, or when you ask.

## JobHack Fill

![JobHack Fill answering a fictional form](fill.png)

1. Open the extensions page in Chrome or Edge, enable **Developer mode**, choose **Load unpacked** and select the **extension** folder. **Browser extension** in the app shows the address of that folder and copies it.
2. On the JobHack tab, open the extension and choose **Connect tab**.
3. Open a job page and use the extension there. **Alt+Shift+K** is the suggested shortcut.

- **Show affinity on listing** displays the match and possible duplicates.
- **Import full job** or **Clip selected listing** brings the job into JobHack.
- **Download tailored PDF** creates a resume for that page.
- **Answer with my JobHack profile** lists the questions, your answers and where each one comes from. Check what you want, including **Attach my resume (PDF)**, and choose **Fill the checked answers**. If the job is in your queue, the file is the one prepared for it.
- **I submitted this application** records an application you sent yourself.

The extension has no submit button. It reads a page only when you use it there, or on a site where you chose **Always read this site**. A site can read values and files as soon as they are filled in. It updates with the app: when JobHack installs a new version, the extension reloads itself on the next connection.

**Open JobHack** can also start the app when it is closed, after you turn on the extension shortcut in **Preferences**.

## Outreach

**Outreach** looks for recruiting addresses published in the postings and company boards you follow. Write from a template, check the source and approve each message. The daily limit is 10. JobHack does not guess private addresses or send LinkedIn messages.

Each job also has **First contact**, with search links and a short text to copy. Contacts keep their history and the next follow-up date.

## Track and learn

- **My jobs** follows each application from saved to offer, with notes, reminders and a company map. **Application performance** compares interview rates by resume, employer or profession.
- **Market** shows the skills most requested in your results and which ones are missing from your resume.
- **Reports** keeps the last 50 runs.
- **Career map** has 15 areas and 48 specialties, each with its search terms, tools and practice.
- **Workbench** stores portfolio projects and recruiter contacts.
- **Local AI review** is optional and works only with a model you already run in [Ollama](https://ollama.com/).

![Six regions in the career map](map.png)

## Career game

Choose a career and a character, earn XP for real tasks and practice interviews in short duels with technical and behavioral questions. Specialties open a skill tree, weekly targets follow your market and the 3D city grows with your progress.

![Map with three job-search missions](city.png)

It is optional. Turn off the game interface in **Preferences** and every job tool keeps working. Practice never adds a skill to your resume.

## Privacy

- Your data stays in `%LOCALAPPDATA%\JobHackPreview021`: resumes, PDFs, jobs, answers, history and the browser sessions used by Autopilot. Email and portal passwords, saved sessions, API keys and legal statements are encrypted with your Windows account. Your Windows account protects the rest.
- JobHack requests public job pages and the public list of its own releases. It sends personal data only in applications and emails you authorize.
- **Backup & restore** creates an encrypted .jhs file with a passphrase that cannot be recovered. It leaves out passwords, portal sessions, protected statements and authorizations.
- **Privacy → Erase local data** removes everything the app stored, including the schedule. Files you exported stay where you saved them. Uninstalling JobHack removes the program and its schedules and leaves your data in place.

Never pay to apply for a job. Do not post real resumes or logs in issues.

The full text is in the [privacy policy](PRIVACY.md).

## Code signing policy

The Windows files are not signed yet. The project is preparing its application to the [SignPath Foundation](https://signpath.org/), which signs open-source projects for free. If it is accepted:

- Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).
- Only JobHack.exe and JobHack-Setup.exe are signed, built from a tag of this repository by its public workflow. Each signature is approved by hand.
- Committer, reviewer and approver: [leoferreirarocha](https://github.com/leoferreirarocha).
- [Privacy policy](PRIVACY.md).

## Build and test

Use Windows x64 and Python 3.14.

```powershell
git clone https://github.com/leoferreirarocha/jobhack.git
cd jobhack
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
powershell -ExecutionPolicy Bypass -File .\build.ps1 -Python .\.venv\Scripts\python.exe
```

The last command runs the tests and creates `dist\JobHack.exe` and `dist\extension`. With [Inno Setup](https://jrsoftware.org/isinfo.php) 6 installed it also creates `dist\JobHack-Setup.exe`. Quit JobHack before building over an older copy. Tests use fictional people and simulated portals and mail. None of them sends an application. See the [test guide](CHECKS.md).

## License

JobHack is free software under the [GNU General Public License, version 3](LICENSE). You can use, study, change and share it. If you distribute a modified version, it stays under the same license, with its source code available. It comes without warranty. Included components keep their own licenses, listed in the [third-party notices](THIRD_PARTY_NOTICES.txt).

## More documentation

- [Automation engine, limits and verification (Portuguese)](AUTOMATION.pt-BR.md)
- [Modules and contributions](MODULES.md) · [Tests](CHECKS.md) · [Design](DESIGN.md) · [Resume benchmark](AUDIT.md)
- [Roadmap](ROADMAP.md) · [Research](RESEARCH.md) · [Research notes (Portuguese)](RESEARCH.pt-BR.md) · [Third-party notices](THIRD_PARTY_NOTICES.txt)
