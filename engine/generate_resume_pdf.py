"""
resume-pdf-engine
=================
One-page, ATS-checked resume and cover letter PDFs from small JSON configs.

Usage:
  python3 generate_resume_pdf.py <key>         # resume from configs/<key>.json
  python3 generate_resume_pdf.py --cl <key>    # cover letter from configs/cl_<key>.json
  python3 generate_resume_pdf.py --list        # list all available configs
  python3 generate_resume_pdf.py               # build ALL resume configs

Your personal details live in profile.json (falls back to profile.example.json).
Your reusable bullets live in bullet_bank.json (falls back to bullet_bank.example.json).

Configs can use these sentinel strings, replaced at load time:
  $OUTPUT_DIR            -> the output folder (default ./output, override with RESUME_OUTPUT_DIR)
  $CONTACT_LINE          -> location | phone | email | linkedin
  $CONTACT_LINE_GH       -> same, plus github
  $EDUCATION_WITH_YEARS  -> education entries with graduation years
  $EDUCATION_NO_YEARS    -> education entries without years

Every resume build is validated:
  - exactly 1 page, bottom gap <= 5mm (whitespace is stretched to fill the page)
  - experience in reverse-chronological order
  - no banned verbs, no near-duplicate bullets, no em/en dashes or smart quotes
  - PDF text is extractable, section headers and contact info are found (ATS parse)
  - optional jd_keywords match against the extracted text
Build aborts on any ERROR. WARN lines are advice.

Requires: pip install -r requirements.txt  (fpdf2, pypdf)
"""

from fpdf import FPDF
import os
import re
import sys
import json

# ============================================================
# PATHS
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIGS_DIR = os.path.join(SCRIPT_DIR, "configs")
OUTPUT_DIR = os.environ.get("RESUME_OUTPUT_DIR") or os.path.join(SCRIPT_DIR, "output")


def _load_json_with_fallback(name):
    """Load <name>.json if present, else <name>.example.json."""
    for fname in (f"{name}.json", f"{name}.example.json"):
        path = os.path.join(SCRIPT_DIR, fname)
        if os.path.isfile(path):
            with open(path) as f:
                return json.load(f), fname
    sys.exit(f"Missing {name}.json (and {name}.example.json). See README.md.")


# ============================================================
# PROFILE (your name, contact info, education)
# ============================================================
PROFILE, PROFILE_FILE = _load_json_with_fallback("profile")

NAME = PROFILE["name"]
PHONE = PROFILE.get("phone", "")
EMAIL = PROFILE.get("email", "")
_contact_parts = [PROFILE.get("location"), PHONE, EMAIL, PROFILE.get("linkedin")]
CONTACT_LINE = "  |  ".join(p for p in _contact_parts if p)
CONTACT_LINE_GH = "  |  ".join(p for p in _contact_parts + [PROFILE.get("github")] if p)


def _education(with_years):
    rows = []
    for e in PROFILE.get("education", []):
        school = e["school"]
        if with_years and e.get("year"):
            school = f"{school}  |  {e['year']}"
        rows.append({"degree": e["degree"], "school": school})
    return rows


EDUCATION_WITH_YEARS = _education(with_years=True)
EDUCATION_NO_YEARS = _education(with_years=False)


# ============================================================
# BULLET BANK - reusable bullets keyed by ID
# ============================================================
BULLETS, BULLET_BANK_FILE = _load_json_with_fallback("bullet_bank")


# ============================================================
# PDF RENDERING ENGINE
# ============================================================

ACCENT_RGB = (25, 60, 112)  # name + section headers


class ResumePDF(FPDF):
    BODY_PT = 10
    BODY_LH = 4.4

    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=7)

    def header_block(self, title, contact_line=None):
        self.set_margins(11, 8, 11)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(*ACCENT_RGB)
        self.cell(0, 7, NAME, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 10)
        self.set_text_color(60, 60, 60)
        self.cell(0, 4.8, title, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 8)
        self.set_text_color(80, 80, 80)
        self.cell(0, 4, contact_line or CONTACT_LINE, align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(1.2)

    def section_header(self, text):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(*ACCENT_RGB)
        self.cell(0, 5.4, text, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*ACCENT_RGB)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(0.7)

    def sub_header(self, text):
        self.set_font("Helvetica", "BI", self.BODY_PT)
        self.set_text_color(60, 60, 60)
        self.multi_cell(0, self.BODY_LH, text)
        self.ln(0.3)

    # NRResumeBuilder change: text is left-aligned (align="L") instead of
    # fpdf2's default justified text, which spread words with wide gaps.
    def body_text(self, text):
        self.set_font("Helvetica", "", self.BODY_PT)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, self.BODY_LH, text, align="L")

    def bullet(self, text):
        self.set_font("Helvetica", "", self.BODY_PT)
        self.set_text_color(30, 30, 30)
        lh = self.BODY_LH
        self.cell(3.2, lh, "-")
        self.multi_cell(0, lh, text, align="L")
        self.ln(0.18)

    def skill_label_width(self, label):
        self.set_font("Helvetica", "B", self.BODY_PT)
        return self.get_string_width(label + " ")

    # NRResumeBuilder change: a skill row is one paragraph, a bold label
    # followed by the list, wrapping back to the left margin. The original
    # padded every label to its own width, so the rows started at different
    # indents (a "staircase").
    def skill_row(self, label, value):
        lh = self.BODY_LH
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", self.BODY_PT)
        self.set_text_color(30, 30, 30)
        self.write(lh, label + " ")
        self.set_font("Helvetica", "", self.BODY_PT)
        self.write(lh, value)
        self.ln(lh)
        self.ln(0.15)

    def job_header(self, company, dates):
        row_h = 4.8
        self.set_font("Helvetica", "B", 9.5)
        self.set_text_color(30, 30, 30)
        self.cell(110, row_h, company)
        self.set_font("Helvetica", "I", 8.5)
        self.set_text_color(80, 80, 80)
        self.cell(0, row_h, dates, align="R", new_x="LMARGIN", new_y="NEXT")
        self.ln(0.5)

    def education_row(self, degree, school):
        lh = self.BODY_LH
        self.set_font("Helvetica", "B", self.BODY_PT)
        self.set_text_color(30, 30, 30)
        self.cell(90, lh, degree)
        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(80, 80, 80)
        self.cell(0, lh, school, align="R", new_x="LMARGIN", new_y="NEXT")

    def save(self, filename, output_dir=None):
        out = output_dir or OUTPUT_DIR
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, filename)
        self.output(path)
        print(f"  {filename} -> {out}/ ({self.pages_count} page(s))")


# ============================================================
# VALIDATION RULES (tune these to taste)
# ============================================================

RESUME_MAX_PAGES = 1
RESUME_MAX_TRAILING_MM = 5.0
FORBIDDEN_PDF_CHARS = ("—", "–", "‘", "’", "“", "”")
BANNED_VERBS = ("spearheaded", "pioneered", "drove", "revolutionized", "orchestrated")
BULLET_CHAR_WARN = 235   # ~2 rendered lines at 10pt; longer reads as a paragraph
MAX_BULLETS_PER_JOB = 6
_DUP_SIMILARITY = 0.8    # word-set Jaccard threshold for near-duplicate bullets
KEYWORD_MATCH_WARN_PCT = 80


class ResumeValidationError(RuntimeError):
    """Resume layout or config failed post-build checks."""


def _iter_config_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for value in obj.values():
            yield from _iter_config_strings(value)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            yield from _iter_config_strings(item)


def _resolved_job_bullets(config):
    """Yield (company, [resolved bullet texts]) per job."""
    for job in config.get("experience") or []:
        texts = []
        for section in job.get("sections") or []:
            for b in section.get("bullets") or []:
                texts.append(BULLETS.get(b, b))
        yield job.get("company", "?"), texts


def _word_set(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _parse_start_date(dates):
    """Extract (year, month) of the role start from a 'Mon YYYY - Mon YYYY | Loc' string."""
    head = dates.split("-")[0].strip()  # part before the date range dash
    m = re.search(r"([A-Za-z]+)\s+(\d{4})", head)
    if not m:
        return None
    mon = _MONTHS.get(m.group(1)[:3].lower())
    if not mon:
        return None
    return (int(m.group(2)), mon)


def _validate_reverse_chronology(config):
    """Roles must run most-recent-first by start date (ATS chronology rule)."""
    errors = []
    parsed = []
    for job in config.get("experience", []):
        company = job.get("company", "?")
        sd = _parse_start_date(job.get("dates", ""))
        if sd is None:
            print(f"  [WARN]  could not parse start date for '{company}' -- "
                  f"chronology not verified")
            continue
        parsed.append((company, sd))
    for i in range(len(parsed) - 1):
        (c1, d1), (c2, d2) = parsed[i], parsed[i + 1]
        if d1 < d2:
            errors.append(
                f"experience out of reverse-chronological order: '{c1}' "
                f"({d1[1]:02d}/{d1[0]}) appears before '{c2}' ({d2[1]:02d}/{d2[0]}). "
                f"List roles most-recent-first."
            )
    return errors


def validate_skill_rows(config):
    """WARN when a skill row is too wide for one line (it would wrap and look messy)."""
    probe = ResumePDF()
    probe.add_page()
    probe.set_margins(11, 8, 11)
    usable = probe.w - probe.l_margin - probe.r_margin
    for label, value in config.get("skills", []):
        label_w = probe.skill_label_width(label)
        probe.set_font("Helvetica", "", ResumePDF.BODY_PT)
        value_w = probe.get_string_width(value)
        if label_w + value_w > usable:
            print(f"  [WARN]  skill row '{label}' wraps to a second line; trim it: \"{value}\"")


def validate_resume_content(config):
    """Banned verbs + duplicate bullets + chronology = errors; length/count = warnings."""
    errors = []
    banned_re = re.compile(r"\b(" + "|".join(BANNED_VERBS) + r")\b", re.IGNORECASE)

    m = banned_re.search(config.get("summary", ""))
    if m:
        errors.append(f"banned verb '{m.group(1)}' in summary")

    errors.extend(_validate_reverse_chronology(config))
    validate_skill_rows(config)

    all_bullets = []
    for company, texts in _resolved_job_bullets(config):
        if len(texts) > MAX_BULLETS_PER_JOB:
            print(f"  [WARN]  {company}: {len(texts)} bullets (max {MAX_BULLETS_PER_JOB} for readability)")
        for t in texts:
            m = banned_re.search(t)
            if m:
                errors.append(f"banned verb '{m.group(1)}' in bullet: \"{t[:60]}...\"")
            if len(t) > BULLET_CHAR_WARN:
                print(f"  [WARN]  bullet is {len(t)} chars (>{BULLET_CHAR_WARN}, wraps past 2 lines): \"{t[:60]}...\"")
            all_bullets.append(t)

    for i in range(len(all_bullets)):
        for j in range(i + 1, len(all_bullets)):
            a, b = _word_set(all_bullets[i]), _word_set(all_bullets[j])
            if not a or not b:
                continue
            jacc = len(a & b) / len(a | b)
            if jacc >= _DUP_SIMILARITY:
                errors.append(
                    f"near-duplicate bullets (similarity {jacc:.0%}): "
                    f"\"{all_bullets[i][:50]}...\" vs \"{all_bullets[j][:50]}...\""
                )
    return errors


def validate_resume_layout(pdf, config):
    errors = []
    if pdf.pages_count != RESUME_MAX_PAGES:
        errors.append(
            f"page count is {pdf.pages_count}; expected exactly {RESUME_MAX_PAGES} page "
            "-- cut a bullet or shorten the summary"
        )
    if pdf.pages_count >= 1:
        tail = _page_remaining(pdf)
        if tail > RESUME_MAX_TRAILING_MM:
            errors.append(
                f"bottom gap is {tail:.1f}mm (max {RESUME_MAX_TRAILING_MM:.0f}mm) -- "
                "large blank space below Education; add a bullet or a skill row"
            )
    for key in ("filename", "title", "summary", "skills", "experience", "education"):
        if key not in config:
            errors.append(f"missing required config key: {key}")
    jobs = config.get("experience") or []
    if not jobs:
        errors.append("experience must include at least one job")
    else:
        has_bullets = any(
            section.get("bullets")
            for job in jobs
            for section in job.get("sections") or []
        )
        if not has_bullets:
            errors.append("experience has no bullets")
    if not config.get("education"):
        errors.append("education must include at least one entry")
    return errors


def _forbidden_char_errors(config):
    """Em/en dashes and smart quotes crash the built-in Helvetica font; catch them first."""
    errors = []
    texts = list(_iter_config_strings(config))
    for section in (config.get("experience") or []):
        for sub in section.get("sections") or []:
            texts.extend(BULLETS.get(b, "") for b in sub.get("bullets") or [])
    for text in texts:
        for ch in FORBIDDEN_PDF_CHARS:
            if ch in text:
                label = {"—": "em dash", "–": "en dash"}.get(ch, "smart quote")
                errors.append(f"forbidden {label} (use a plain hyphen or straight quote): \"{text[:60]}...\"")
                break
    return errors


def validate_cover_letter_layout(pdf):
    errors = []
    if pdf.pages_count != 1:
        errors.append(f"page count is {pdf.pages_count}; expected exactly 1 page")
    return errors


def _page_remaining(pdf):
    return (pdf.h - pdf.b_margin) - pdf.get_y()


# ============================================================
# RESUME BUILDER (auto-fits whitespace to fill exactly one page)
# ============================================================

_BASE_SEC = 0.35
_BASE_JOB = 0.55
_BASE_EDU = 0.65
_W_SEC = 0.4
_W_JOB = 1.0
_W_EDU = 0.8
# Hard caps: generous whitespace reads better than cramped text
_MAX_SEC = 4.0
_MAX_JOB = 6.0
_MAX_EDU = 6.5


def _render_resume(config, sec_gap=_BASE_SEC, job_gap=_BASE_JOB, edu_gap=_BASE_EDU):
    pdf = ResumePDF()
    pdf.add_page()
    pdf.header_block(config["title"], contact_line=config.get("contact_line"))

    pdf.section_header("PROFESSIONAL SUMMARY")
    pdf.body_text(config["summary"])
    pdf.ln(sec_gap)

    pdf.section_header("TECHNICAL SKILLS")
    for label, value in config["skills"]:
        pdf.skill_row(label, value)
    pdf.ln(sec_gap)

    pdf.section_header("PROFESSIONAL EXPERIENCE")
    for i, job in enumerate(config["experience"]):
        pdf.job_header(job["company"], job["dates"])
        for section in job["sections"]:
            if section.get("header"):
                pdf.sub_header(section["header"])
            for b in section["bullets"]:
                pdf.bullet(BULLETS.get(b, b))
        if i < len(config["experience"]) - 1:
            pdf.ln(job_gap)
    pdf.ln(edu_gap)

    if config.get("certifications"):
        pdf.section_header("CERTIFICATIONS")
        pdf.set_font("Helvetica", "", ResumePDF.BODY_PT)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(0, ResumePDF.BODY_LH, "  |  ".join(config["certifications"]), align="L")
        pdf.ln(sec_gap)

    pdf.section_header("EDUCATION")
    for edu in config["education"]:
        pdf.education_row(edu["degree"], edu["school"])

    return pdf


def _gap_counts(config):
    n_sec = 2 + (1 if config.get("certifications") else 0)
    n_job = max(len(config["experience"]) - 1, 0)
    return n_sec, n_job


def _compute_gaps(extra_space, n_sec, n_job):
    total_w = n_sec * _W_SEC + n_job * _W_JOB + 1 * _W_EDU
    per_unit = extra_space / max(total_w, 1)
    return (
        min(_BASE_SEC + per_unit * _W_SEC, _MAX_SEC),
        min(_BASE_JOB + per_unit * _W_JOB, _MAX_JOB),
        min(_BASE_EDU + per_unit * _W_EDU, _MAX_EDU),
    )


def build_resume(config):
    errors = _forbidden_char_errors(config)
    if errors:
        raise ResumeValidationError(f"{config['filename']}:\n  - " + "\n  - ".join(errors))

    pdf = _render_resume(config)

    # Slightly too long: squeeze the gaps before giving up.
    if pdf.pages_count > 1:
        for t in (0.08, 0.12, 0.18, 0.24, 0.30, 0.36, 0.42, 0.48, 0.54):
            candidate = _render_resume(
                config,
                max(0.12, _BASE_SEC - t),
                max(0.12, _BASE_JOB - t),
                max(0.12, _BASE_EDU - t),
            )
            if candidate.pages_count == 1:
                pdf = candidate
                break
        else:
            pdf = candidate

    # Short: binary-search the gap sizes so the page ends near the bottom.
    if pdf.pages_count == 1:
        remaining = _page_remaining(pdf)
        if remaining > 3:
            n_sec, n_job = _gap_counts(config)
            lo, hi = 0.0, remaining
            best = pdf
            for _ in range(20):
                mid = (lo + hi) / 2
                sg, jg, eg = _compute_gaps(mid, n_sec, n_job)
                candidate = _render_resume(config, sg, jg, eg)
                if candidate.pages_count == 1:
                    best = candidate
                    lo = mid
                else:
                    hi = mid
            pdf = best

    errors = validate_resume_layout(pdf, config) + validate_resume_content(config)
    if errors:
        raise ResumeValidationError(
            f"{config['filename']}:\n  - " + "\n  - ".join(errors)
        )

    tail = _page_remaining(pdf) if pdf.pages_count == 1 else 0
    out_dir = config.get("output_dir") or OUTPUT_DIR
    pdf.save(config["filename"], output_dir=out_dir)
    if pdf.pages_count == 1:
        print(f"  layout OK (bottom gap {tail:.1f}mm)")

    validate_pdf_output(os.path.join(out_dir, config["filename"]), config)


# ============================================================
# POST-BUILD PDF VALIDATION (ATS parsability + keyword match)
# ============================================================

REQUIRED_SECTIONS = ["PROFESSIONAL SUMMARY", "TECHNICAL SKILLS", "PROFESSIONAL EXPERIENCE", "EDUCATION"]


def validate_pdf_output(pdf_path, config):
    try:
        from pypdf import PdfReader
    except ImportError:
        print("  [skip] pypdf not installed -- ATS parse check skipped")
        return

    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""

    errors = []
    warnings = []

    if not text.strip():
        errors.append("PDF text extraction returned EMPTY -- ATS cannot parse this file")
        _print_validation(errors, warnings)
        return

    text_upper = text.upper()
    for section in REQUIRED_SECTIONS:
        if section not in text_upper:
            errors.append(f"ATS section header missing: '{section}'")

    if NAME.upper() not in text_upper:
        errors.append(f"Name '{NAME}' not found in extracted text")
    if PHONE and PHONE not in text:
        warnings.append("Phone number not found in extracted text")
    if EMAIL and EMAIL.lower() not in text.lower():
        warnings.append("Email not found in extracted text")

    word_count = len(text.split())
    if word_count < 200:
        warnings.append(f"Word count is {word_count} -- unusually short for a resume")
    if word_count > 800:
        warnings.append(f"Word count is {word_count} -- may be too dense for 1 page")

    jd_keywords = config.get("jd_keywords", [])
    if jd_keywords:
        text_lower = text.lower()
        hits = {kw: kw.lower() in text_lower for kw in jd_keywords}
        hit_count = sum(hits.values())
        match_pct = hit_count / len(jd_keywords) * 100
        if match_pct < KEYWORD_MATCH_WARN_PCT:
            warnings.append(
                f"ATS keyword match: {match_pct:.0f}% ({hit_count}/{len(jd_keywords)}) "
                f"-- below {KEYWORD_MATCH_WARN_PCT}% threshold"
            )
            missed = [k for k, v in hits.items() if not v]
            warnings.append(f"  Missing keywords: {', '.join(missed[:10])}")
        else:
            print(f"  ATS keyword match: {match_pct:.0f}% ({hit_count}/{len(jd_keywords)}) -- PASS")

    _print_validation(errors, warnings)

    if errors:
        raise ResumeValidationError(
            f"PDF validation failed for {config['filename']}:\n  - " + "\n  - ".join(errors)
        )


def _print_validation(errors, warnings):
    if not errors and not warnings:
        print("  ATS parse check: PASS (text extractable, all sections found, contact info present)")
        return
    for e in errors:
        print(f"  [ERROR] {e}")
    for w in warnings:
        print(f"  [WARN]  {w}")


# ============================================================
# COVER LETTER BUILDER
# ============================================================

class CoverLetterPDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_margins(18, 16, 18)
        self.set_auto_page_break(auto=True, margin=16)

    def header_block(self, contact_line=None):
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(*ACCENT_RGB)
        self.cell(0, 6, NAME, align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 8)
        self.set_text_color(80, 80, 80)
        self.cell(0, 4, contact_line or CONTACT_LINE, align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(6)

    def date_and_address(self, date_str, hiring_manager="Hiring Manager"):
        self.set_font("Helvetica", "", 9)
        self.set_text_color(30, 30, 30)
        self.cell(0, 4.5, date_str, new_x="LMARGIN", new_y="NEXT")
        self.ln(3)
        self.cell(0, 4.5, f"Dear {hiring_manager},", new_x="LMARGIN", new_y="NEXT")
        self.ln(3)

    def paragraph(self, text):
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(30, 30, 30)
        self.multi_cell(0, 4.5, text, align="L")
        self.ln(2.5)

    def closing(self, name=NAME):
        self.ln(1)
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(30, 30, 30)
        self.cell(0, 4.5, "Sincerely,", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)
        self.set_font("Helvetica", "B", 9.5)
        self.cell(0, 4.5, name, new_x="LMARGIN", new_y="NEXT")

    def save(self, filename, output_dir=None):
        out = output_dir or OUTPUT_DIR
        os.makedirs(out, exist_ok=True)
        self.output(os.path.join(out, filename))
        print(f"  {filename} -> {out}/ ({self.pages_count} page(s))")


def build_cover_letter(config):
    errors = _forbidden_char_errors(config)
    if errors:
        raise ResumeValidationError(f"{config['filename']}:\n  - " + "\n  - ".join(errors))

    pdf = CoverLetterPDF()
    pdf.add_page()
    pdf.header_block(config.get("contact_line"))
    pdf.date_and_address(config["date"], config.get("hiring_manager", "Hiring Manager"))
    for para in config["paragraphs"]:
        pdf.paragraph(para)
    pdf.closing()
    errors = validate_cover_letter_layout(pdf)
    if errors:
        raise ResumeValidationError(
            f"{config['filename']}:\n  - " + "\n  - ".join(errors)
        )
    pdf.save(config["filename"], output_dir=config.get("output_dir"))


# ============================================================
# JSON CONFIG LOADER
# ============================================================

_SENTINEL_MAP = {
    "$OUTPUT_DIR": OUTPUT_DIR,
    "$CONTACT_LINE": CONTACT_LINE,
    "$CONTACT_LINE_GH": CONTACT_LINE_GH,
    "$EDUCATION_WITH_YEARS": EDUCATION_WITH_YEARS,
    "$EDUCATION_NO_YEARS": EDUCATION_NO_YEARS,
}


def _resolve_sentinels(obj):
    if isinstance(obj, str) and obj in _SENTINEL_MAP:
        return _SENTINEL_MAP[obj]
    if isinstance(obj, dict):
        return {k: _resolve_sentinels(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve_sentinels(item) for item in obj]
    return obj


def load_json_config(path):
    with open(path) as f:
        cfg = json.load(f)
    cfg = _resolve_sentinels(cfg)
    if "skills" in cfg:
        cfg["skills"] = [tuple(s) for s in cfg["skills"]]
    return cfg


def _discover_configs():
    """Scan configs/ and return (resume_keys, cover_letter_keys)."""
    resume_keys = {}
    cl_keys = {}
    if not os.path.isdir(CONFIGS_DIR):
        return resume_keys, cl_keys
    for fname in sorted(os.listdir(CONFIGS_DIR)):
        if not fname.endswith(".json"):
            continue
        key = fname[:-5]
        path = os.path.join(CONFIGS_DIR, fname)
        if key.startswith("cl_"):
            cl_keys[key[3:]] = path
        else:
            resume_keys[key] = path
    return resume_keys, cl_keys


def _resolve(prefix, key):
    path = os.path.join(CONFIGS_DIR, f"{prefix}{key}.json")
    return load_json_config(path) if os.path.isfile(path) else None


# ============================================================
# CLI
# ============================================================

def main(args):
    failures = 0
    resume_keys, cl_keys = _discover_configs()
    print(f"(profile: {PROFILE_FILE}, bullets: {BULLET_BANK_FILE})")

    if not args:
        print("Generating ALL resume configs...")
        for key, path in resume_keys.items():
            print(f"Generating {key}...")
            try:
                build_resume(load_json_config(path))
            except ResumeValidationError as exc:
                failures += 1
                print(f"VALIDATION FAILED ({key}):\n{exc}", file=sys.stderr)

    elif args[0] == "--list":
        print("Resume configs (configs/<key>.json):")
        for key, path in resume_keys.items():
            try:
                cfg = load_json_config(path)
                print(f"  {key:28s} -> {cfg['filename']}  ({cfg.get('title', '?')})")
            except Exception as exc:
                print(f"  {key:28s} -> ERROR: {exc}")
        if cl_keys:
            print("\nCover letter configs (use --cl <key>):")
            for key, path in cl_keys.items():
                try:
                    cfg = load_json_config(path)
                    print(f"  {key:28s} -> {cfg['filename']}  ({cfg.get('company', '?')})")
                except Exception as exc:
                    print(f"  {key:28s} -> ERROR: {exc}")
        return 0

    elif args[0] == "--cl":
        for key in args[1:]:
            cfg = _resolve("cl_", key)
            if not cfg:
                print(f"Unknown cover letter config: '{key}'. Use --list to see available.")
                failures += 1
                continue
            print(f"Generating cover letter: {key}...")
            try:
                build_cover_letter(cfg)
            except ResumeValidationError as exc:
                failures += 1
                print(f"VALIDATION FAILED ({key}):\n{exc}", file=sys.stderr)

    else:
        for key in args:
            cfg = _resolve("", key)
            if not cfg:
                print(f"Unknown config: '{key}'. Use --list to see available configs.")
                failures += 1
                continue
            print(f"Generating {key}...")
            try:
                build_resume(cfg)
            except ResumeValidationError as exc:
                failures += 1
                print(f"VALIDATION FAILED ({key}):\n{exc}", file=sys.stderr)

    if failures:
        print(f"\n{failures} build(s) failed.", file=sys.stderr)
        return 1
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
