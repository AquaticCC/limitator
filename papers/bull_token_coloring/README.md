# Exact online token coloring of the bull graph

Yingtao Chen · [Paper source](bull_token_coloring.tex) · [Computational audit](../../experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md) · [Research contributions](../../RESEARCH_CONTRIBUTIONS.md)

For width $w \ge 1$, the optimal worst-case palette has size $w+\lfloor(w+4)/6\rfloor$. The paper also characterizes winning partial colorings for $s\ge 1$ and $w\le 6s+1$, where $s$ counts spare colors.

Section 2 gives the lower bound. Sections 3–7 derive the winning-state criterion and construct the matching online strategy. Section 8 shows why the width restriction on the criterion matters.

## Reproduce the paper

Run these commands from this directory with Python and a LaTeX distribution that provides TikZ, booktabs, microtype and hyperref.

```sh
python3 -B check_tex.py
latexmk -pdf -interaction=nonstopmode -halt-on-error bull_token_coloring.tex
```

The first command checks the source structure, references and two proof clarifications. The second builds the self-contained paper. The [reproduction notes](../../experiments/composition/bull_review_20261228/研究记录与复现.md) explain the separate five-vertex game enumeration and the 39 integer checks shared by cvc5 and Z3. Earlier notes in the experiment archive document the development of the argument.
