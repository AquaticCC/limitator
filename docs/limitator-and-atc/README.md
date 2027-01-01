# Limitator and the Arithmetic Tensor Curve

[Project home](../../README.md) · [中文版](README_zh.md) · [Eight points of comparison](#eight-points-of-comparison) · [Sources and scope](#sources-and-scope)

Research figures · 1 January 2027

## From Measurement to Construction

A scheduler replaces a node with a module. An arithmetic geometer changes the tensor price used to construct a curve. What can each change leave intact? The figure compares two answers under their respective hypotheses. It also asks how a relation can be known when its individual terms remain undetermined.

[Full-size PNG](en/from-measurement-to-construction.png) · [PDF with source links](en/from-measurement-to-construction.pdf)

![Limitator preserves minimum uniform spare capacity under module replacement. For selected systems, ATC XXIX preserves full period matrices across prices. The second example compares a height ratio with a fixed coefficient difference.](en/from-measurement-to-construction.png)

## Eight points of comparison

Two machines have three slots each. After two one-slot jobs arrive, four slots remain. Can the scheduler accept a job that needs a whole machine? The total alone leaves the answer open. Placing both small jobs on the same machine keeps the other one free.

[Full-size PNG](en/eight-dimensions-comparison.png) · [PDF with source links](en/eight-dimensions-comparison.pdf)

![Comparison of inference, replacement, freedom of choice, exclusion, starting points, construction, limits and goals. The closest parallel is replacement. The main difference concerns what each construction can change.](en/eight-dimensions-comparison.png)

Neon, Carbon and Astra are names used for AI assistants in Yingtao Chen’s project discussions. Their ratings express qualitative judgments about ideas and methods. They carry no numerical weights or peer-review status. Row 7 distinguishes what aggregate observations can miss from how the systems evolve.

## Sources and scope

| Question | Evidence and limits |
| --- | --- |
| Where did the design questions come from? | [Limitator v1.0.0, §2.2](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/Limitator_v1.0.0_en.md#L85-L89) discusses [arithmetic tensor geometry](https://github.com/openai/math/tree/2c4c41bc28c6b9ea621a8ca587988cfff55c269c/preprints/Arithmetic-tensor-geometry-December-11-2026) and [synthetic arithmetic cohomology I](https://github.com/openai/math/tree/5fb5af031f96140e0879663415a68e2969072960/preprints/Synthetic-arithmetic-cohomology-I-Construction-and-Riemann-Roch-December-25-2026). The comparison with [ATC I](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/I/README.md) is retrospective. Each result rests on its own proof. |
| What can a scheduler infer? | [The two-machine example](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/Limitator_v1.0.0_en.md#L157-L191) uses jobs of one slot or a whole machine. The [module replacement theorem](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/module_replacement/limitator_module_replacement.tex#L555-L573) assumes an empty start, nested or disjoint internal requests, and whole-module participation in requests spanning modules. [Naming an internal leaf](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/module_replacement/limitator_module_replacement.tex#L691-L706) can invalidate a summary. |
| What survives a change of price? | [ATC XXIX](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L354-L402) compares the full period matrices of selected systems across admissible tensor prices. [The general case remains open](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L240-L251). The wireframes illustrate choices of price and imply no equivalence of the curves. |
| What can remain fixed when values vary? | The rods stand on level ground under the same oblique parallel rays. In [the odd-prime example in XXIX](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L488-L547), the curve stays fixed. The specified rank-zero tests determine the difference between two coefficients of the same order. [An aggregate determinant test](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L1133-L1179) can miss differences between components. |
| What can nonnegativity rule out? | In a project example with three fixed moments on the unit interval, two nonnegative polynomials bound the fourth moment. Each endpoint selects one distribution. [ATC I](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/I/paper.tex#L16699-L16712) uses limits of section ranks on multiple copies to rule out nonintegral multiplicities. |

**Timeline.** All times use Beijing time (UTC+8). The [SAC merge](https://github.com/openai/math/pull/11), [Limitator v1.0.0 release](https://github.com/AquaticCC/limitator/releases/tag/v1.0.0) and [ATC merge](https://github.com/openai/math/pull/12) are public repository events. The blueprint, interface note and two-rod note use project file timestamps for modification, creation and modification, respectively. These dates establish the sequence of recorded events only.

**Credits.** The quotation translates Chen’s wording from 31 December 2026. The header illustration was generated with ImageGen. The diagrams are schematic. [DOI 10.5281/zenodo.25733642](https://doi.org/10.5281/zenodo.25733642) identifies Limitator v1.0.0. The two figures were prepared later.
