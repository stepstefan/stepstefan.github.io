# PDF CV

The PDF linked from the CV page is generated from `assets/json/resume.json`, the same file the website reads. It is not written by hand.

## Rebuild after every change to the CV

```bash
tools/cv/build.sh
```

This writes `assets/pdf/CV_Stefan_Stepanovic.pdf`. Commit it together with the change to `resume.json`. Nothing rebuilds it automatically: if you skip this step, the site and the PDF disagree.

## What is here

| File                | Purpose                                                                                       |
| ------------------- | --------------------------------------------------------------------------------------------- |
| `resume_to_tex.py`  | Turns `resume.json` into LaTeX. A new kind of field in the JSON needs a matching change here. |
| `cv_template.tex`   | Page layout, compiled with `lualatex`.                                                        |
| `check_pdf_text.py` | Fails if any text from `resume.json` is missing from the PDF. Needs `pymupdf`.                |
| `fonts/`            | Roboto (SIL Open Font License) and Roboto Slab (Apache License 2.0), the website's typefaces. |

## Requirements

`python3` and `lualatex` with the packages `fontspec`, `geometry`, `xcolor`, `tabularx`, `microtype` and `hyperref`.
