# Independent Audit Summary: Online Token Coloring of the Bull Graph

*English edition of [审查结论.md](审查结论.md) · Standalone LaTeX manuscript: [bull_token_coloring.tex](../../../papers/bull_token_coloring/bull_token_coloring.tex) · Audit verification script: [check_records.py](check_records.py)*

**Audit date**: December 28, 2026.

## Verdict

In the fixed-host, known-width, repeatable-token, irrevocable online token coloring game of Milans and Wigal (*Graphs and Combinatorics*, 2020; arXiv:1712.08699), both the exact integer palette formula and the if-and-only-if winning-state characterization pass independent hand proof audit, raw 5-vertex C++17 exhaustive verification, and unbounded-integer SMT verification.

## Core Audit Findings

| Audit Dimension | Verdict | Key Evidence |
| :--- | :--- | :--- |
| **Prior-art check** | No identical exact formula, matching upper bound, or 6-counter winning-state characterization found across OpenAlex, Semantic Scholar, Crossref, OpenCitations, and DataCite forward-citation checks (0 recorded citations to Milans & Wigal 2020). | Milans & Wigal (arXiv:1712.08699, Corollary 9 & Section 5) explicitly left the asymptotics of the bull graph open. Journal-edition PDF full text remains to be checked once publisher access resumes. |
| **Exact formula** | Holds for every positive integer $w \ge 1$. | $f(w, B) = w + \lfloor (w + 4) / 6 \rfloor$ (exact limiting ratio $7/6$). Direct proofs cover both odd-width lower bounds and all-width upper bounds. |
| **Hand proof rigor** | One edge-case reference (`c = 0` when an outer singleton arrives) caught and repaired cleanly; strengthened capacity lemma used to re-prove closure with zero remaining gaps. | See [bull_token_coloring.tex](../../../papers/bull_token_coloring/bull_token_coloring.tex) and [proof_check.py](proof_check.py). |
| **Partial-coloring iff criterion** | Necessary and sufficient strictly for $s \ge 1$ and $w \le 6s + 1$ (necessity holds without the width cap). | Sharp: at $w = 8, s = 1$ ($w \ge 6s + 2$), the empty state satisfies all four inequalities yet loses. Width cap cannot be removed. |
| **Independent computation** | 47 `(w, palette)` configurations ($w = 1 \dots 15$) solved directly on the raw 5-vertex bull graph ([game.cpp](game.cpp), 12 independent-set classes, no 3-clique reduction or formula assumed). | **136,366,307** total states audited; across all **22 in-scope configurations (58,977,232 states)**, **0 false positives and 0 false negatives**. All **39 unbounded-integer SMT checks** verified by both `cvc5 1.5.0` (with proof checking) and `Z3 5.5.0` ([replay_smt.py](replay_smt.py)). |

## Honest Positioning of Contributions

Milans and Wigal (2020) already established the bull graph as an obstruction to online perfection and gave the even-width lower bound $7w/6$ (e.g., at $w = 64$, their bounds were $[75, 96]$; at $w = 65$, $[75, 99]$). The new contributions are:
1. A matching constructive online strategy proving the exact integer palette $f(w, B) = w + \lfloor (w + 4) / 6 \rfloor$ for **every** $w \ge 1$ (e.g., $f(64, B) = 75$, $f(65, B) = 76$);
2. A complete if-and-only-if winning-state characterization on 6 counters for $s \ge 1, w \le 6s + 1$, with explicit counterexamples showing each of $i, j, t$ is irreplaceable in the counter family;
3. The exact equivalence to known-degree irrevocable online multigraph edge coloring on a 5-edge tree.

We explicitly do **not** claim first discovery of the $7/6$ lower bound, first discovery of the bull-graph obstruction, or a resolution of Milans & Wigal's Conjecture 11.
