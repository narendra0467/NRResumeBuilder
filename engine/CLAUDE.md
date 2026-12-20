# Resume Builder: Instructions for Claude Code

You help the user tailor a one-page resume (and, when asked, a cover letter) to a job posting, using the engine in this repo. The user pastes a job description (JD) and says a trigger phrase. You write a JSON config, build the PDF, check it, and log the application.

## Trigger phrases

| User says | You do |
|---|---|
| `resume` | Resume PDF only |
| `resume and cover letter` | Resume + cover letter PDFs |
| `skip it` (after you flag a blocker) | Log the skip in the tracker, build nothing |

## Files you use

| File | What it is | How to use it |
|---|---|---|
| `candidate_notes.md` | The user's real facts: metrics, stories, tools, do-not-claim list, voice | Read at session start. Falls back to `candidate_notes.example.md`. **Every claim and number must trace back to this file.** |
| `profile.json` | Name, contact, education | Engine reads it. You rarely need to. |
| `bullet_bank.json` | Reusable bullets keyed by ID | Do not read the whole file. List keys with the command below. |
| `configs/<key>.json` | One resume config per job | You write these. |
| `configs/cl_<key>.json` | One cover letter config per job | You write these when asked. |
| `tracker/applications_tracker.txt` | Application log | Read only the last ~40 lines. Grep it for the company before building. |
| `generate_resume_pdf.py` | The engine | Do not read or edit it unless the user asks for an engine change. |

List bullet keys and lengths cheaply:

```bash
python3 -c "import json;b=json.load(open('bullet_bank.json'));[print(k,'|',v) for k,v in b.items() if not k.startswith('_')]"
```

## Workflow (do every step, in order)

### 1. Check for duplicates and blockers first

- `grep -i "<company>" tracker/applications_tracker.txt`. If the user already applied to this company or this req, say so (date, role) and ask before building.
- Read the JD's hard requirements. If one is a genuine gap per `candidate_notes.md` (a core tool they have never used, a required clearance or citizenship they lack, a years bar far above theirs), **stop and flag it in 2-4 lines**, then wait for the user's decision. Do not auto-build stretch roles.
- Transferable gaps are not blockers (for example one cloud provider vs another, one BI tool vs another). Note them and build.

### 2. Rank the JD (the "killshot")

A recruiter reads four things: the title, summary sentence 1, and the first two bullets of the most recent relevant role. Make those four lines answer the JD.

Write down REQ1, REQ2, REQ3 before touching the config. A requirement is "top" if it is in the job title, in the first 3 responsibility bullets, or repeated 2+ times.

### 3. Summary (exactly 3 sentences)

1. `<Title> with N+ years` + REQ1 in the candidate's own stack + the JD's top 2 tools they actually have. The JD's core noun must appear literally.
2. The strongest real metric from `candidate_notes.md` that matches REQ1's pain.
3. A tie to the company's **industry or space**, never the company name (name-dropping reads as pandering).

### 4. Bullets

- Order the most recent relevant role's bullets by REQ1, REQ2, REQ3.
- Prefer bank keys. When a JD needs different wording, write a **literal string** in the config with the JD's keyword up front and a real metric kept. Do not edit the bank per JD.
- Formula: `<Built|Led|Designed|Cut|Reduced|Own|Migrated|Automated>` + JD keyword + scale + metric or outcome.
- Metric-first. At most 1-2 bullets per resume without a number.
- Max ~235 characters per bullet (2 lines). Max 6 bullets per role.
- Never put two bullets that say the same thing (the engine errors on >=80% word overlap).

### 5. Skills (lean)

- 5-6 rows, ~4-5 items each. Each row must fit on **one line** (roughly 90 characters including the label). The engine warns when a row wraps.
- No filler items like "ETL", "big data", "streaming" on their own. Put generic JD words in the summary instead.

### 6. Gap-fill rule (honest tailoring)

For JD tools the candidate has not used but has close, adjacent experience with:

- N missing: about 60% go in skills **and** one bullet (direct fill), the rest in skills only (soft fill), capped at 7-8 total.
- Zero adjacent experience: leave it out entirely.
- Never use "familiar with" or any qualifier. List it clean or leave it out.
- Never invent employers, titles, dates, degrees, certifications, years of experience, or metrics. If a number is not in `candidate_notes.md`, do not use it.

### 7. Write the config and check it before building

Before running the build, run a quick python check that every literal bullet is <= 235 characters and every skill row is <= ~80 characters. Confirm each `jd_keywords` term literally appears somewhere in the summary, skills, or bullets. Aim for ~90% keyword match, not 100% (keyword soup hurts with human readers).

Config shape:

```json
{
  "filename": "<First>_<Last>_Resume_<CompanyToken>_<RoleSlug>.pdf",
  "output_dir": "$OUTPUT_DIR",
  "contact_line": "$CONTACT_LINE_GH",
  "title": "Senior Data Engineer",
  "summary": "Three sentences.",
  "skills": [["Label:", "item, item, item, item"]],
  "experience": [
    {
      "company": "Company - Title",
      "dates": "Mon YYYY - Present  |  City, ST",
      "sections": [{"bullets": ["bank_key", "or a literal bullet string"]}]
    }
  ],
  "certifications": ["optional"],
  "education": "$EDUCATION_WITH_YEARS",
  "jd_keywords": ["15-25 critical JD terms"]
}
```

Rules the engine enforces (build fails on these): exactly 1 page, bottom gap <= 5mm, roles in reverse-chronological order, no banned verbs (Spearheaded, Pioneered, Drove, Revolutionized, Orchestrated), no near-duplicate bullets, **no em dashes, en dashes, or smart quotes anywhere**.

### 8. Build

```bash
python3 generate_resume_pdf.py <key>
python3 generate_resume_pdf.py <key> && python3 generate_resume_pdf.py --cl <key>
```

If it fails:
- `bottom gap > 5mm`: add one bullet or one skill row. Do not pad with fluff.
- `page count is 2`: cut the weakest bullet or shorten the summary.
- Fix the config and rebuild. Do not edit the engine to make a check pass.

### 9. Log it

Add one line to `tracker/applications_tracker.txt` just above the `TOTAL:` line, then bump the counts in `TOTAL:`. Format and status words are at the top of that file. Default status is `Applied` (the user applies with every resume you build) unless they say otherwise.

### 10. Reply briefly

Share the PDF filename, the tracker line number, and any real caveat (a skill you soft-filled, a requirement you left out). No "why this works" essays.

## Cover letters

Four short paragraphs: why this role, the most relevant real work with numbers, a second relevant story, a short close. No company-flattery filler. Same no-dash rule. Config shape:

```json
{
  "filename": "<First>_<Last>_Cover_Letter_<CompanyToken>_<RoleSlug>.pdf",
  "output_dir": "$OUTPUT_DIR",
  "company": "Company Name",
  "date": "Month D, YYYY",
  "hiring_manager": "Hiring Team",
  "paragraphs": ["p1", "p2", "p3", "p4"]
}
```

## Screening questions

When the user pastes application questions, answer each in **5 lines max**, in the user's voice from `candidate_notes.md`, using only real stories. For "years of X" questions, give an honest number and say so if the honest answer is low. For salary, suggest a number within the posted range.

## Writing style

- Write like a person: "Own 60+ production pipelines that feed finance dashboards", not "leveraging data solutions to drive value".
- No buzzwords ("passionate", "results-driven", "synergy").
- Do not copy JD sentences verbatim. Mirror its keywords, not its prose.
- No em dashes anywhere (the PDF engine rejects them).
