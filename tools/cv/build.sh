#!/usr/bin/env bash
# Build the PDF CV from assets/json/resume.json.
#
#   tools/cv/build.sh    rebuild assets/pdf/CV_Stefan_Stepanovic.pdf
#
# Needs: python3, lualatex. The text check also needs the Python package pymupdf.
set -euo pipefail
cd "$(dirname "$0")"

root=../..
resume="$root/assets/json/resume.json"
published="$root/assets/pdf/CV_Stefan_Stepanovic.pdf"

mkdir -p build
python3 resume_to_tex.py "$resume" cv_template.tex build/cv.tex "$(LC_ALL=C date +'%B %Y')"
for _ in 1 2; do
  if ! lualatex -interaction=nonstopmode -halt-on-error -output-directory=build build/cv.tex >build/lualatex.log; then
    echo "lualatex failed. Last lines of tools/cv/build/lualatex.log:" >&2
    tail -n 25 build/lualatex.log >&2
    exit 1
  fi
done

if python3 -c "import pymupdf" 2>/dev/null; then
  python3 check_pdf_text.py "$resume" build/cv.pdf
else
  echo "Skipped the text check: install it with 'pip install pymupdf'." >&2
fi
cp build/cv.pdf "$published"
echo "Published PDF updated: assets/pdf/CV_Stefan_Stepanovic.pdf"
