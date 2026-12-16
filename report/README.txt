CS680 final report: Nikhil Kanade

Files
  project.tex        report source (main file, as the course template names it)
  references.bib     bibliography (BibTeX, plainnat author-year)
  cs680report.sty    STAND-IN style that copies the proposal's layout
  project.pdf        compiled report: 7 pages of main text, then
                     acknowledgement/AI-use declaration, references, appendix

Before submitting
  1. Download the course template zip from the course webpage. Put its style
     file next to project.tex, leave it unchanged, and change line 5 of
     project.tex (\usepackage{cs680report}) to that style file's name. Copy
     any preamble lines the course project.tex requires. Then rebuild:
       pdflatex project && bibtex project && pdflatex project && pdflatex project
  2. The code link (the \repolink macro near the top of project.tex) points to
     https://github.com/M1cr0wave/CS480-Project.
