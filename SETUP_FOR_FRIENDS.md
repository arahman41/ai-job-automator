# Job search assistant: setup for a friend or family member

This is a job-application helper that runs inside Claude Code on YOUR computer. It finds postings, checks fit, tailors a CV and cover letter to each role, and prepares interviews. Your details stay on your machine.

## What you need (about 30 minutes)
1. **Claude Code** (https://claude.com/claude-code). Needs a Claude Pro or Max plan, or API credits.
2. **Python 3.10+** and `pip install pypdf`.
3. **Bun** (https://bun.sh) for the job-board search tools.
4. **LaTeX** with `lualatex` and `xelatex`: MiKTeX on Windows, TinyTeX on Mac or Linux. The longer notes are in `SETUP.md`.
5. **Git** and a free GitHub account.

## Steps
1. Make your own PRIVATE copy. Do not fork: a fork is always public, and setup writes your name, phone and work history into files.
   ```
   gh repo clone ai-job-search-dev/ai-job-search my-job-search
   cd my-job-search
   git remote rename origin upstream
   gh repo create my-job-search --private --source=. --remote=origin --push
   ```
   (Or unzip the folder you were sent and run `git init`.)
2. Open the folder in Claude Code and type `/setup`. It asks about your background, saves a profile, and sets up your CV and letter templates. Be honest: it only writes claims you confirm.
3. Add job boards for your country with `/add-portal` (LinkedIn works almost everywhere).
4. Daily use:
   - `/scrape` finds new postings
   - `/rank` shortlists them
   - `/apply <link>` writes a tailored CV and cover letter and checks them
   - `/interview` prepares you for a call
5. Read every document yourself before you send it. Never let the assistant submit for you without checking.

## Keep it private
- Never share your own copy of the folder after `/setup`: it contains your personal details.
- Never commit passwords or API keys. The `.gitignore` already skips PDFs and private data files.
- Share this clean template, not your filled-in one.

## The hunt features (extra commands in this package)
- `/today` gives your daily routine. `/hunt` searches every source for fresh roles, builds a CV and cover letter per role, finds recruiters and drafts outreach emails. `/outreach` runs follow-ups, `/send` sends approved emails through your Outlook in Chrome, `/assist` fills an application form and stops before submit, `/engine` builds one application with a checker, and `/compare` turns an outside review into permanent rules.
- One-time setup for the build engine: copy `documents/applications/_engine/bank.example.json` to `bank.json` and fill in YOUR real contact details, education and bullets (true facts only). Add your own required contact line to `docs/lessons_rules.json` (a `required_regex` rule) if you want the checker to enforce it.
- Create `documents/applications/_engine/answers.json` with your standard form answers (work authorization, pay, links). It stays on your machine. Never put passwords in it.
- `/hunt` works best with the Claude in Chrome extension, an Apollo connector (contact emails) and signed-in job sites. Without them it still finds roles and drafts materials.
- Nothing is sent or submitted unless you say so. Start with plain `/hunt` and review the results before you ever use `/hunt go`.
- Add to `.gitignore`: `documents/`, `answers.json`, `secrets.json`, `job_search_tracker.csv`, `job_search_outreach.csv`.
