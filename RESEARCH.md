# JobPilot design notes

The references below inform individual choices. They do not evaluate JobPilot or predict an individual applicant's results.

## Search and matching

[Belot, Kircher and Muller](https://academic.oup.com/restud/article/86/4/1411/5115940) studied occupational search suggestions. JobPilot surfaces neighboring occupations when a resume overlaps with multiple listings. A user can narrow the list or add specialist terms. A filter is applied before counting market terms. Each distinct listing contributes at most one count per skill. This is a local sample of available postings, with no claim to represent the entire market.

## Resume support

[Research on writing assistance](https://www.nber.org/papers/w30886) motivated a reviewable edit step. [Greenhouse parsing guidance](https://support.greenhouse.io/hc/en-us/articles/200989175-Unsuccessful-resume-parse) informs the single-column PDF. JobPilot selects original evidence with frequency weights and ranks achievements within role boundaries. It uses measured line lengths and A4 page bounds, and reads the finished file back with pypdf. This checks extraction order and page count. A human still needs to check the meaning, especially after PDF imports with multiple columns or complex dates.

## Contact and follow-up

[Research on weak ties](https://pubmed.ncbi.nlm.nih.gov/36107999/) informs the team lookup option. It does not establish that bulk email improves hiring outcomes. The introduction workflow presents public recruiting channels with their original context and requires approval of a finite set of individual messages. The scheduler cannot approve introductions.

## Architecture

- `sources.py` normalizes postings from [Greenhouse](https://docs.greenhouse.io/job-board), [Lever](https://github.com/lever/postings-api), [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api), [Workable](https://help.workable.com/hc/en-us/articles/115012771647-Using-the-Workable-API-to-create-a-careers-page) and GitHub communities. Bilingual title alternatives and source excerpts live in `discovery.py`. The catalog is in `catalog.py`. New adapters must handle empty boards, malformed links and temporary failures.
- `matching.py` ranks term overlap with a small-sample adjustment. Recent postings receive a modest lift that tapers over time. Stale listings go last when sorted by relevance. `documents.py` imports files. `onepage.py` composes and checks drafts. The PDF uses system fonts where available.
- `service.py` stores a per-user SQLite profile and serializes delivery actions. `outreach.py` handles explicit batch approval. `delivery.py` handles SMTP, [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) and Task Scheduler.
- `app.py` binds to loopback on a dynamic port. A per-session token protects API requests. The frontend ships with local fonts and icons.

A future employer directory would require separate opt-in profiles and a revocation flow. The current app has no employer-facing service or central applicant database.
