# Compositional Limitators

**Laminar Module Replacement and Exact Quotients in Synchronous Online Scheduling**

Yingtao Chen · [Paper source](limitator_module_replacement.tex) · [Proof and computational audit](PROOF_AUDIT_EN.md) · [Research contributions](../../RESEARCH_CONTRIBUTIONS.md)

The paper studies which local measurements preserve future scheduling options. The module replacement theorem assumes an empty start, laminar structure inside each module and whole-module participation in cross-module requests. Under these assumptions, replacing an upper-level node preserves offline feasibility and the minimum uniform spare count.

The [companion paper on the bull graph](../bull_token_coloring/bull_token_coloring.tex) supplies the exact spare count for the three-module crossing example.

## Reproduce the paper

Run these commands from this directory with Python and a LaTeX distribution that provides TikZ, booktabs, microtype and hyperref.

```sh
python3 -B check_tex.py
latexmk -pdf -interaction=nonstopmode -halt-on-error limitator_module_replacement.tex
```

The source check also compares selected numerical claims with the archived [composition tables](../../experiments/composition/) when the repository layout is intact. The paper itself compiles from one source file.
