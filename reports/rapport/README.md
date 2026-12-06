# Rapport (P7): LaTeX source

- `main.tex`: the report, an evaluation report that follows the jury grid: one section per part P1–P7, one subsection per criterion, then the bonuses (French, black only, no title, 8 pages, limit 10). `figures/`: the figures it uses.
- Build (run it twice so the "page X / N" footer is filled in):
  ```
  cd reports/rapport && pdflatex main.tex && pdflatex main.tex
  ```
  This uses pdflatex because LuaLaTeX is not usable on this machine (`luaotfload` is missing). `babel-french` is not installed either, so the French typography is typed by hand and hyphenation is turned off.
- **Still to fill in** (search for `\tbd{`, shown as `[…]` in the PDF): the USB wattmeter readings after the jury slot (§5.6 and table 5), and the YOLO11n-seg / YOLO12n-seg rows of the multi-architecture comparison (§8.1, table 7). The wattmeter values also go in `p6/watts.json`; re-run the agent to add the energy axis to its Pareto chart.
- Every number comes from `results.md`, `phone/results/` and `p6/runs/20261206_035657_llm_n803/`.
