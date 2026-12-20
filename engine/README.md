# resume-pdf-engine

Build a clean, one-page, ATS-friendly resume PDF from a small JSON file, tailored to each job posting in minutes. It works on its own from the command line, or with [Claude Code](https://claude.com/claude-code): paste a job description, type `resume`, and get a tailored PDF plus an entry in your application log.

![Sample resume](docs/sample-resume.png)

*The sample above is a fictional candidate, built from the files in this repo. [PDF version](docs/sample-resume.pdf).*

## Why use it

- **Always exactly one page.** The engine measures the page and stretches or tightens spacing so content ends at the bottom. If it still does not fit, the build fails and tells you what to cut or add.
- **ATS checks after every build.** It extracts the text back out of the PDF, the way an applicant tracking system would. Then it confirms the section headers, your name, and your contact info are readable, and scores how many of the job's keywords appear.
- **Writing guardrails.** Builds fail on overused verbs (Spearheaded, Orchestrated...), near-duplicate bullets, roles out of date order, and em dashes or curly quotes that some parsers mangle. You also get warnings for bullets longer than 2 lines and skill rows that wrap.
- **One bullet bank, many resumes.** Write each accomplishment once, give it a key, and pick keys per job. Override any bullet with custom text when a posting needs different wording.
- **Cover letters** from the same contact info and style.
- **Plain text all the way down.** Every resume is a JSON file you can diff, copy and keep in git.

## Quick start

Requires Python 3.9+.

```bash
git clone https://github.com/riazshaik-nm/resume-pdf-engine.git
```

```bash
cd resume-pdf-engine
```

```bash
pip install -r requirements.txt
```

Build the sample resume and cover letter:

```bash
python3 generate_resume_pdf.py example_data_engineer && python3 generate_resume_pdf.py --cl example_data_engineer
```

PDFs land in `output/`. You should see:

```text
Generating example_data_engineer...
  Jordan_Rivera_Resume_ExampleCo_Sr_DE.pdf -> .../output/ (1 page(s))
  layout OK (bottom gap 2.8mm)
  ATS keyword match: 94% (15/16) -- PASS
  ATS parse check: PASS (text extractable, all sections found, contact info present)
```

## Make it yours (5 minutes)

**1. Copy the example files.** Your copies are gitignored, so your phone number and private notes never get committed by accident.

```bash
cp profile.example.json profile.json
```

```bash
cp bullet_bank.example.json bullet_bank.json
```

```bash
cp candidate_notes.example.md candidate_notes.md
```

```bash
cp tracker/applications_tracker.example.txt tracker/applications_tracker.txt
```

**2. Fill in `profile.json`** with your name, contact info and education. Leave a field empty (`""`) to hide it.

```json
{
  "name": "Your Name",
  "location": "City, ST",
  "phone": "+1 555-555-5555",
  "email": "you@example.com",
  "linkedin": "linkedin.com/in/you",
  "github": "github.com/you",
  "education": [
    {"degree": "B.S. in Computer Science", "school": "Your University", "year": "2020"}
  ]
}
```

**3. Write your bullet bank** in `bullet_bank.json`. One entry per accomplishment, keyed by a short ID. Lead with the result and include a number.

```json
{
  "acme_pipeline_perf": "Cut a nightly load from 3 hours to 40 minutes with incremental reads, with no missed deadlines in 8 months",
  "acme_dq": "Added automated data quality checks to 60+ pipelines, catching bad loads before they reached dashboards"
}
```

**4. Copy the sample config** and edit it for your first job posting.

```bash
cp configs/example_data_engineer.json configs/acme_sr_de.json
```

```bash
python3 generate_resume_pdf.py acme_sr_de
```

**5. (Optional) Fill in `candidate_notes.md`** if you will use Claude Code. It holds your real metrics, stories, the tools you can claim, and what you must never claim. Claude only uses numbers from this file.

## Config reference

One file per job: `configs/<key>.json`. Build it with `python3 generate_resume_pdf.py <key>`.

| Key | Required | What it does |
|---|---|---|
| `filename` | yes | Output PDF name, e.g. `Your_Name_Resume_Acme_Sr_DE.pdf` |
| `output_dir` | no | Where to save. Use `"$OUTPUT_DIR"` (default `./output`) |
| `contact_line` | no | `"$CONTACT_LINE"` or `"$CONTACT_LINE_GH"` (adds GitHub), or any custom string |
| `title` | yes | Line under your name, e.g. `Senior Data Engineer` |
| `summary` | yes | Your summary paragraph. Three sentences works best |
| `skills` | yes | List of `["Label:", "item, item, item"]` rows. Keep each to one line |
| `experience` | yes | List of roles, most recent first (see below) |
| `certifications` | no | List of strings, printed on one line |
| `education` | yes | `"$EDUCATION_WITH_YEARS"`, `"$EDUCATION_NO_YEARS"`, or a list of `{"degree", "school"}` |
| `jd_keywords` | no | 15-25 key terms from the job posting. Checked against the finished PDF |

Each role in `experience`:

```json
{
  "company": "Acme Corp - Senior Data Engineer",
  "dates": "Mar 2022 - Present  |  Remote",
  "sections": [
    {
      "header": "Optional sub-heading",
      "bullets": ["bank_key", "Or write a one-off bullet as a literal string"]
    }
  ]
}
```

`dates` must start with `Mon YYYY` so the engine can check the role order.

Cover letters go in `configs/cl_<key>.json` and build with `--cl <key>`:

```json
{
  "filename": "Your_Name_Cover_Letter_Acme_Sr_DE.pdf",
  "output_dir": "$OUTPUT_DIR",
  "company": "Acme Corp",
  "date": "January 15, 2027",
  "hiring_manager": "Hiring Team",
  "paragraphs": ["...", "...", "...", "..."]
}
```

## Commands

| Command | What it does |
|---|---|
| `python3 generate_resume_pdf.py <key>` | Build `configs/<key>.json` |
| `python3 generate_resume_pdf.py <key1> <key2>` | Build several |
| `python3 generate_resume_pdf.py --cl <key>` | Build the cover letter `configs/cl_<key>.json` |
| `python3 generate_resume_pdf.py --list` | List every config |
| `python3 generate_resume_pdf.py` | Build every resume config |

Set `RESUME_OUTPUT_DIR=/some/folder` to send PDFs somewhere other than `./output`.

## What the checks mean

| Check | Level | Fix |
|---|---|---|
| Page count is 2 | error | Cut the weakest bullet or shorten the summary |
| Bottom gap > 5mm | error | Add one real bullet or a skill row. The engine already stretched the spacing as far as it looks good |
| Roles out of order | error | List roles most recent first |
| Banned verb | error | Use Built, Led, Designed, Cut, Reduced, Owned, Migrated, Automated |
| Near-duplicate bullets | error | Two bullets share 80%+ of their words. Drop or rewrite one |
| Em dash, en dash or curly quote | error | Use a plain hyphen, comma, or straight quote |
| Bullet > 235 characters | warning | It runs past 2 lines. Tighten it |
| More than 6 bullets in a role | warning | Recruiters skim. Keep the best 6 |
| Skill row wraps | warning | Drop an item or two from that row |
| Keyword match < 80% | warning | Lists the missing terms. Add the ones you can honestly claim |

You can change the limits (banned verbs, bullet length, gap size, accent color) in the `VALIDATION RULES` block near the top of `generate_resume_pdf.py`.

## Using it with Claude Code

`CLAUDE.md` turns Claude Code into a resume assistant that follows a fixed, honest workflow:

1. Checks your tracker for a previous application to the same company.
2. Flags hard blockers (a core tool you have never used, a required clearance) and waits for your decision instead of building anyway.
3. Ranks the posting's top 3 requirements and mirrors them in your summary and first bullets.
4. Uses only numbers and tools from your `candidate_notes.md`. It never invents metrics, titles or certifications.
5. Writes the config, builds the PDF, fixes any failed check, and logs the application.

To start, open Claude Code in this folder and send:

```text
Read CLAUDE.md, candidate_notes.md, and the last 40 lines of tracker/applications_tracker.txt. Reply "Ready." and wait for a job description.
```

Then paste a job description and type `resume` (or `resume and cover letter`). If Claude flags a blocker, reply `build it` or `skip it`. You can also paste screening questions from an application, and it answers each in 5 lines or fewer, in your voice.

`.claude/settings.json` pre-approves the build command, so you are not asked for permission on every build.

## Project layout

```text
generate_resume_pdf.py          the engine (resume + cover letter + checks)
profile.example.json            sample contact info and education
bullet_bank.example.json        sample bullet bank
candidate_notes.example.md      sample facts sheet for Claude Code
CLAUDE.md                       Claude Code workflow
configs/example_*.json          sample resume and cover letter configs
tracker/                        application log template
docs/                           sample output
```

Files you create (`profile.json`, `bullet_bank.json`, `candidate_notes.md`, `tracker/applications_tracker.txt`, your `configs/*.json`, `output/`) are in `.gitignore`. That way you can fork this repo publicly without publishing your personal data. If you keep your fork private and want them versioned, delete those lines from `.gitignore`.

## Tips that get more callbacks

- **One resume per job.** Copy your last config, re-rank the posting's top 3 requirements, and reorder bullets to match. It takes 5 minutes once your bullet bank is good.
- **Numbers in every bullet you can.** "Cut runtime 3 hrs to 40 min" beats "improved performance".
- **Aim for about 90% keyword match, not 100%.** Stuffing every term in reads as keyword soup to the human who reads it after the ATS.
- **Lean skills.** 5-6 rows of 4-5 items reads stronger than 10 crowded rows.
- **Never claim what you cannot discuss in an interview.**

## License

MIT. See [LICENSE](LICENSE).
