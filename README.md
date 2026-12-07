# AI Job Automator

A job-search assistant that runs inside [Claude Code](https://claude.com/claude-code) on your own computer. It finds fresh postings, checks fit, builds a one-page CV and a short cover letter for each role, finds recruiters, drafts outreach, and fills application forms up to the submit button. Your profile, tracker and documents stay on your machine.

Built on the open-source [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) framework (MIT, see `LICENSE`) with added hunt, outreach and form-assist commands. Not affiliated with Anthropic.

## What you need
- Claude Code (Pro or Max plan, or API credits), Python 3.10+, `pip install pypdf`
- [Bun](https://bun.sh) for the job-board search tools
- LaTeX with `lualatex` and `xelatex` (MiKTeX on Windows, TinyTeX on Mac or Linux). See `SETUP.md`
- Git and `gh`
- Optional, for the full hunt: the Claude in Chrome extension, an Apollo connector (contact emails), and signed-in job sites

## Setup (about 30 minutes)
1. Clone this repo, then make it PRIVATE before you add anything personal:
   ```
   gh repo clone arahman41/ai-job-automator my-job-search
   cd my-job-search
   git remote rename origin upstream
   gh repo create my-job-search --private --source=. --remote=origin --push
   ```
   Do not fork. A fork of a public repo is public, and setup writes your name, phone and work history into files.
2. Open the folder in Claude Code and run `/setup`. Answer honestly: it only writes claims you confirm.
3. Copy `documents/applications/_engine/bank.example.json` to `bank.json` and fill in your real contact details, education and bullets. Only true facts.
4. Copy `documents/applications/_engine/answers.example.json` to `answers.json` and fill in your standard form answers (links, pay, work authorization). Never put passwords in it.
5. Optional: add a required contact-line rule to `docs/lessons_rules.json` so the checker enforces your phone and email.

## Using the hunt features
| Command | What it does |
|---|---|
| `/today` | Your daily routine and what is due |
| `/hunt` | Searches employer job boards, LinkedIn, freehire, Simplify, Indeed, Built In, Hiring Cafe, Dice, Handshake and more (several need Chrome and your own sign-ins), keeps fresh roles (posted within 7 days, date verified), builds a CV and letter per role, finds recruiters, drafts outreach. Nothing is sent or submitted |
| `/hunt go` | Same, then submits applications that pass the safety gates and sends approved emails |
| `/outreach` | Runs the follow-up cadence and drafts replies |
| `/send` | Sends approved emails through your Outlook in Chrome, with the CV and letter attached |
| `/assist <key>` | Fills one application form and stops before submit |
| `/engine <posting>` | Builds one application with an independent checker |
| `/compare <review>` | Turns an outside review of your CV into permanent rules |

Start with plain `/hunt` and read what it produces before you ever use `/hunt go`. Review every CV and letter yourself.

## Job sources
- Work with Python or Bun alone: `python tools/board_scan.py` (edit its SETTINGS block first), the LinkedIn and freehire tools in `.agents/skills/`, and the Simplify listings.
- Need your own connectors: Indeed, Gmail (Handshake digest), Apollo (contacts).
- Need Claude in Chrome and your own sign-ins: Handshake, Hiring Cafe, Dice, Built In, Wellfound, Y Combinator, Welcome to the Jungle, Gulf job sites.

## Optional extras
- Check that tracked postings are still open (`python tools/liveness_check.py`, needs Node): `git clone --depth 1 https://github.com/career-ops-hq/career-ops.git ~/tools/career-ops`, then in that folder `npm install --ignore-scripts --no-save js-yaml@5 undici@7 dotenv@18`.
- A writing-cleanup skill (such as `humanizer`) is useful for a final pass on letters. Review any third-party skill before installing it.

## Safety
- It never creates accounts, types passwords, or solves CAPTCHAs. You sign in to sites yourself.
- Form filling goes through `tools/assist_guard.py`, which blocks unsafe clicks and unknown hosts.
- Keep `documents/`, `answers.json`, `secrets.json` and your tracker files out of git. The `.gitignore` already skips most of them.
- Do not share your filled-in copy. Share this clean template.
