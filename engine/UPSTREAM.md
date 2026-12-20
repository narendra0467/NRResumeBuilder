# Where this folder comes from

This folder is a copy of [riazshaik-nm/resume-pdf-engine](https://github.com/riazshaik-nm/resume-pdf-engine) at commit `eeabe47` ("Initial commit: resume-pdf-engine template"). It is MIT-licensed (see `LICENSE`).

There is one local change, in `generate_resume_pdf.py`, marked "NRResumeBuilder change":

- body text, bullets, certifications and cover letter paragraphs are left-aligned instead of justified (justified text left wide gaps between words);
- each skill row is one paragraph, a bold label followed by the list and wrapping back to the margin, so rows no longer start at different indents.

The same change is saved as `../patches/engine-layout.patch`.

To take a newer version of the repo:

1. Copy its files over this folder.
2. Reapply the patch from the project root: `git apply --directory=engine patches/engine-layout.patch`
3. Restart the app.
