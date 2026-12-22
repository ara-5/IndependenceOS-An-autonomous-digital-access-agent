# What else helps people with inaccessible websites

Checked on 22 December 2026. **Primary** means the fact was read on the organisation's own page; **secondary** means a search summary or third-party article; **not verified** means we could not read the source.

| Option | What it does | Where it stops | Source status |
|---|---|---|---|
| Screen readers (NVDA, JAWS, VoiceOver) | Read out what the page exposes | Cannot name a field the page leaves unlabelled; the user still has to work out cryptic errors | Our own audit of the test portal (`results_audit.json`): 3 of 4 fields announced with no name |
| Accessibility overlay widgets | A script the site owner installs that claims to fix the page | The FTC's final order (22 Apr 2025, USD 1 million) found accessiBe's claim that its widget could make any website WCAG-compliant unsubstantiated | Primary (ftc.gov press release) |
| General AI browser agents | Carry out web tasks; the user approves or declines actions on screen | Not designed for screen-reader or voice-only use; OpenAI's help page no longer offers "agent mode" and does not mention screen readers | Primary (help.openai.com, "Agentic tools in ChatGPT") |
| Be My Eyes / Be My AI | Free image description and volunteer video calls | Describes what the camera sees; does not fill in websites | Secondary (app store and support pages via search) |
| Research: Morae (CMU and UC Berkeley, 2025) | A UI agent that pauses at decision points so blind users can choose | Research prototype | **Not verified**: the paper PDF was too large to fetch; search abstract only |

## Size of the problem
- WebAIM Million, February 2026 scan of the top 1,000,000 home pages: **95.9%** had detected WCAG 2 failures, and **51%** had form inputs with missing labels (primary, webaim.org/projects/million).
- WHO: at least 2.2 billion people have a near or distance vision impairment (fact sheet dated 10 Feb 2026, primary). Most of these are correctable, so we do not use this number as our audience.

## What we claim, and do not
- We found no agent built for blind and low-vision users that completes web forms by voice with the safeguards here. That is "we found none", not "there is none".
- We do not claim to make a site accessible or compliant: overlays tried that and the FTC acted. IndependenceOS works for one user, on one task, and says when it cannot.
