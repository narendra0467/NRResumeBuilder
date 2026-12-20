# NR Resume Builder

A small app that runs on your own computer. Paste a job posting and it builds a one-page, ATS-checked resume (and, if you want, a cover letter) tailored to that job. It also keeps track of where you applied. It works for one person or several, such as a couple job hunting together, and on Windows, macOS and Linux.

The resume work follows the [resume-pdf-engine](https://github.com/riazshaik-nm/resume-pdf-engine) repo (MIT), included in `engine/`. **Claude Code** reads the posting and follows that repo's `CLAUDE.md` rules to write the resume. Then the repo's engine builds the PDF and checks it.

## Quick start

You need:

- **Python 3.9 or newer**
- **Claude Code**, installed and signed in once (run `claude` in a terminal and log in). The app uses it to write the resumes, and that use counts toward your Claude plan's usage.

```bash
git clone https://github.com/narendra0467/NRResumeBuilder.git
cd NRResumeBuilder
python3 setup.py --person "Your Full Name"
```

On Windows, use `py -3 setup.py --person "Your Full Name"`. Add another `--person "..."` for each extra person.

Setup does the following:

- creates `.venv`;
- makes a private folder for each person in `people/`;
- puts a **Resume Builder** shortcut on your Desktop (on Windows also in the Start menu; on a Mac also in ~/Applications);
- checks that Claude Code can be found;
- opens the app at http://127.0.0.1:5100.

After that, double-click **Resume Builder** whenever you want to use it. It starts the app if needed and opens the page. **Stop Resume Builder** shuts it down.

## Setting up (for AI agents)

If a user asked you to set this repo up, do these steps in order:

1. **Check Python.** Run `python3 --version` (or `py -3 --version` on Windows); it must be 3.9 or newer.
2. **Check Claude Code.** Run `claude --version`.
   - If it is missing, tell the user to install it from https://docs.claude.com/en/docs/claude-code/setup and to run `claude` once to sign in.
   - The app cannot write resumes without it. If it is installed somewhere unusual, set `NRRB_CLAUDE` to the full path of the `claude` program.
3. **Ask the user for the full name of each person** who will build resumes. Do not guess.
4. **Run setup** from the repo folder: `python3 setup.py --person "Full Name"`, with one `--person` per person (`py -3` on Windows).
   - It is safe to run again; existing `people/` folders are left alone.
   - Use `--no-shortcut` or `--no-open` only if the user asks.
5. **Fill in each person's facts.** Offer to do this from their current resume, and read the resume they give you.
   - The files are in `people/<firstname>/`:
     - `profile.json`: name, location, phone, email, optional LinkedIn and GitHub, and **at least one `education` entry**. The engine refuses to build without one.
     - `bullet_bank.json`: one entry per accomplishment, copied **word for word** from their resume, keyed `company_topic`.
     - `candidate_notes.md`: roles with exact company lines and dates, the only numbers that may be used, tools they can claim, what they must never claim, stories, and voice.
   - Copy facts only; never invent a metric, tool, title or date.
   - Replace em dashes, en dashes and curly quotes with plain `-` and straight quotes.
   - Leave `FILL IN` where you do not know, and tell the user which ones are left.
6. **Never commit, upload or print `people/`.** It holds personal data and is git-ignored on purpose.
7. **Tell the user how to open it.** Point them to the **Resume Builder** shortcut. If setup did not start the app, start it with `start.cmd` (Windows) or `sh start.command` (macOS/Linux).

## Using it

1. **New resume**:
   - pick the person;
   - enter company, job title and the posting link;
   - paste the whole job description;
   - tick "Also write a cover letter" if you want one;
   - click **Build the resume**.
2. Claude Code runs in that person's folder, which is a working copy of the engine repo, and follows its `CLAUDE.md` step by step:
   - looks for an earlier application to the same company;
   - stops and asks first if there is a hard blocker (for example a required clearance);
   - ranks the top 3 requirements;
   - writes the config using only the person's own facts, and the repo's gap-fill rule;
   - builds with the engine until every check passes;
   - logs it in the tracker.

   This takes about 1 to 4 minutes, and the page shows each step.
3. When it is done:
   - **Download resume PDF** saves `<FirstName>_Resume_<first two letters of the company>.pdf`;
   - **Open the job posting** to apply, then set the status to **Applied**, which also updates the tracker;
   - paste the application form's screening questions to get short answers in the person's own voice.
4. The **Setup** tab edits the person's three facts files. **Tracker** shows the repo's application log. **Theme** switches between following the computer, light and dark.

Claude Code is started with only the file tools and these commands: `python3 generate_resume_pdf.py`, `python3 -c`, `grep`, `tail`, `head`, `ls`, `wc`. No MCP servers or connectors are loaded, and it is told not to edit the engine or the facts files. Everything stays on this computer, except what Claude Code sends to Claude to write the resume.

## Folders

```text
setup.py            one-time setup (venv, people folders, desktop shortcut, Claude Code check)
server.py           the app (Python standard library only), http://127.0.0.1:5100
web/                the page
engine/             copy of riazshaik-nm/resume-pdf-engine (see engine/UPSTREAM.md)
patches/            the one local change to the engine, as a patch
templates/          starting facts files for a new person
start.cmd/stop.cmd            Windows launchers
start.command/stop.command    macOS/Linux launchers
people/<name>/      PRIVATE, git-ignored: profile.json, bullet_bank.json, candidate_notes.md,
                    configs/, output/ (PDFs), tracker/, builds.json
```

Each time the app starts, it copies `engine/generate_resume_pdf.py`, `engine/CLAUDE.md` and `engine/.claude/settings.json` into each person's folder, so the engine stays the single source.

## The one change to the engine

The engine's text is left-aligned instead of justified, and each skill row is a single paragraph (bold label, then the list) instead of a hanging indent. Justified text and staircase skill rows made the page look machine-made. Everything else is the repo's code, unchanged. See `engine/UPSTREAM.md` and `patches/engine-layout.patch`.

## License

The engine in `engine/` is MIT-licensed by its author (`engine/LICENSE`).
