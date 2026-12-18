# Design decisions for JobHack

## Reading a posting in 0.18

The three chapters follow decisions a candidate makes. Which requirements match? What does the company actually say? What can I do next? On desktop a sticky panel keeps the selected document and tailoring action beside the description. On a phone a shortcut reappears when the action scrolls out of reach.

The [5S showcase](https://www.awwwards.com/sites/5s) inspired the image-led opening. The [Chrome scrollytelling guide](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/scrollytelling?hl=en) informed the sticky chapters and scroll-linked transitions. The skyline moves behind the job header, the reading line follows scroll position and the current chapter lights up. Desktop snapping uses proximity between chapters. Readers can pause between them, select text or navigate by keyboard. Reduced motion disables the animated transitions and snapping.

## Start with a job

A visitor should be able to type a role, inspect one result and find its original posting without learning the game. The primary navigation sits above the search. On narrow screens it collapses into a menu. The avatar and settings stay within reach. The initial illustration, fonts, controls and short sounds are delivered locally. The first results screen uses fictional data in the [public preview](preview.png).

| Reference | What we took from it |
| --- | --- |
| [Teenage Engineering](https://teenage.engineering/) and [Work Louder](https://www.worklouder.cc/) | Compact controls, tactile states and short labels around a clear central object. |
| [Frans Hals Museum](https://franshalsmuseum.nl/en) and [5S](https://5scontent.com/homepage/) | A strong image and expressive headline carry the opening screen. Reading surfaces stay calm. |
| [Rockstar Games VI](https://www.rockstargames.com/VI) | A saturated sky, character silhouette and a feeling of setting out on a journey. JobHack uses an original pixel-art city and original characters. |
| [Awwwards Mobile Excellence checklist](https://www.awwwards.com/mobile-excellence-guidelines.pdf) | Keep primary actions visible and test actual narrow layouts. A screenshot alone cannot show whether forms are usable. |

Barlow Condensed in heavy italic is reserved for short display text. Space Grotesk carries job titles and forms. Magenta identifies action and selection. The document editor deliberately offers an independent print palette. Employers see a conventional one-column document.

## Let people set the pace

The game is optional. Selecting a quest leads to the relevant tool. A short practice session uses fictional interview answers with explanations. Users can repeat it without losing points. The activity log stores the day, action type and points. No employer, job title, email address or resume text is needed in that log. Color choices unlock at levels 2 and 3. Completing actions and multi-step missions unlocks accessories. The city uses generated geometry, with one WebGL draw call per frame, and a fallback illustration. Job search features remain accessible at every level.

A [meta-analysis of gamification in education](https://link.springer.com/article/10.1007/s11423-023-10337-7) found gains in perceived autonomy and motivation with limited effects on competency. Its population and measures differ from a job search. This informed the decision to make practice optional and keep scores private. Anecdotes in a [community discussion about habit trackers](https://www.reddit.com/r/getdisciplined/comments/1xyhiax/gamified_habit_trackers_what_made_you_quit_the/) suggested testing fatigue from streaks and logging overhead. Each activity pays once per day, with no lost streak and no pressure to send more messages.

The [University of Michigan interview guide](https://careercenter.umich.edu/content/interviewing-resources) informed practice around concrete examples. Practice choices are fictional. Adapt them to facts you can explain and defend.

## Make feedback useful

The interface pairs visual changes with text. New profiles enable interaction sounds and brief shake by default. Both can be disabled. Browser audio starts on interaction. The shake applies only to feedback. A reduced-motion preference takes precedence. The light palette and hidden game panels are separate preferences. The draft editor warns before losing an unexported edit. See [Nielsen Norman Group on user control and feedback](https://www.nngroup.com/articles/ten-usability-heuristics/), [W3C on motion from interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions) and [W3C on text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html). A complete accessibility audit remains on the [roadmap](ROADMAP.md).

## Decide what belongs on the page

- The [University of Michigan resume guide](https://alumni.umich.edu/career/guides/resume/) allows recent graduates to lead with education. JobHack treats years from last year through next year or ongoing study as a cue. A short course can trigger the same rule. Override the order when experience is the stronger evidence.
- A job reference and location are routing details. The draft drops common reference patterns and recognizable location suffixes. Inspect unfamiliar titles before exporting. A title can be switched off or edited.
- Common Portuguese and English section headings map to one section. A short introduction can become a summary. The source language guides the headings. Text is never automatically translated.
- The [Greenhouse resume parsing notes](https://support.greenhouse.io/hc/en-us/articles/200989175-Unsuccessful-resume-parse) inform the single column, ordinary text headings and separate lines for contact details. The result must fit one A4 page and pass local text readback. This tests one parser. Different hiring systems can interpret the same PDF differently.
- Prioritize supported skills and achievements. Keep the role and dates attached to the evidence. Review omissions, dates, language and proficiency manually. The [Georgetown resume guide](https://careercenter.georgetown.edu/major-career-guides/resumes-cover-letters/resume-formatting-tips/) is a useful reference when shortening a draft.

## Reproduce the review

Run the unit suite and optional [Edge test](tests/check_ui.py) described in the [README](README.md). The test uses a fresh directory with fictional data. It exercises the first search, theme switching, mobile navigation, interview challenge, download, an edit cancellation and a saved font. Inspect the resulting PDF visually as a separate step when changing font metrics. No credential or real application is needed.
