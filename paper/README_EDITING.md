# How to edit and compile the paper

Folder contents:

- `main.tex`: the whole paper (text, equations, tables, references).
- `figures/`: the five images used in the paper.
- `README_EDITING.md`: this file.

## 1. Compile it

**Easiest: Overleaf (no installation).**
1. Go to overleaf.com, choose *New Project > Upload Project* and upload the zip.
2. Make sure `main.tex` is the main file and press *Recompile*.

**On your Mac.**
1. Install MacTeX (or the smaller BasicTeX) and open a terminal in this folder.
2. Run `latexmk -pdf main.tex`. This creates `main.pdf`. Run it again after every edit.
3. Editors that work well: TeXShop (comes with MacTeX), or VS Code with the "LaTeX Workshop" extension.

## 2. Finish the red TODO markers

Search `main.tex` for `\todo{` (in the PDF they appear in red and start with "TODO:"). The ones to fill in:

1. **Author line:** affiliation, email, GitHub and LinkedIn links.
2. **Introduction:** keep or delete the sentence about your earlier front-wing wind-tunnel study (and add a reference if you keep it).
3. **Section 3.1, bullet "Flap -15":** what the -15 means (for example the flap angle reduced by 15 degrees).
4. **Section 3.1, bullet "S1223 v1, v2, v3":** what differs between the three wings.
5. **Table 1 (CFD set-up):** CFD software, turbulence model, half or full model, domain size, mesh, wing span/chord/angle of attack, convergence criterion.
6. **Figure 1 caption:** confirm that the images show the Original (baseline) wing.
7. **Section 3.4:** the GitHub URL.
8. **Acknowledgements:** add mentors, team or course if you want.

When everything is filled in, hide any remaining markers by changing the `\todo` line near the top of `main.tex` to `\newcommand{\todo}[1]{}`.

## 3. Common edits

- **Change the title, author or date:** the `\title`, `\author` and `\date` lines near the top.
- **Replace a figure:** save the new image in `figures/` with the same file name, or change the name inside `\includegraphics{...}`. The CFD images (`original_seccio.png`, `original_estela.png`) have Catalan labels; regenerate them in English if you prefer, and update the caption.
- **Add a wing to the tables:** add one row to Table 3 (wings), Table 6 (gaps) and Table 7 (lap times). Row format: `Name & value & value & ... \\`. Columns are separated by `&` and rows end with `\\`.
- **Add a reference:** add a `\bibitem{key} ...` line in the `thebibliography` block, then cite it in the text with `\cite{key}`.
- **Add a section:** `\section{Title}` (or `\subsection{...}`). Cross-references use `\label{...}` and `\ref{...}`; LaTeX renumbers them automatically.
- **Equations:** inside `\begin{equation} ... \end{equation}`. Notation shortcuts: `\ClA` and `\CdA` are the downforce and drag areas.

## 4. If a compile fails

- Read the first line of the log that starts with `!`: it gives the line number.
- The most common cause is a special character in the text. Write `\%` for a percent sign, `\&` for an ampersand, `\_` for an underscore and `\#` for a hash.
- A missing figure error means the file name in `\includegraphics` does not match the file in `figures/` (names are case sensitive).
