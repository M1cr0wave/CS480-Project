CS480 final report: Nikhil Kanade

Built on the course LaTeX template (project.sty and watml.sty from the
course zip, both unchanged).

Files
  project.tex      report source
  references.bib   bibliography (biblatex, as the template uses)
  project.sty      course style file, unchanged
  watml.sty        course macros file, unchanged
  project.pdf      compiled report: 7 pages of main text, then the
                   acknowledgement/AI-use declaration, references, appendix

Build (Overleaf does this automatically; locally it needs biber):
  pdflatex project && biber project && pdflatex project && pdflatex project
