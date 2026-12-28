# When Must the Lower Layer Know the Next Step in Advance?

*Stage 3 Research Note — English Edition (Chinese original: [stage3_elbow_autonomy_zh.md](stage3_elbow_autonomy_zh.md); companion script: [autonomy.py](autonomy.py))*

This note analyzes a provable time-ordered four-link planar arm benchmark (`autonomy.py`, building on `verify.py`). All formulas follow strictly from Euclidean geometry and do not rely on ATG or SAC arithmetic theorems.

---

## 1. Separating Lower-Level Autonomy from Upper-Level Escalation

The upper layer specifies only the hand position $H$, not elbow coordinates. The lower layer observes the obstacle forecast and joint pose, and knows the upcoming lateral amplitude $P$ (which may be left or right) while prior hand histories for both branches are identical.

Let $A_g$ denote the set of pre-closure preparation strategies admitting at least one valid continuation for branch $g$.
* If $A_- \cap A_+ \neq \varnothing$, choosing a common preparation yields **0-bit lower-level autonomy**.
* If $A_- \cap A_+ = \varnothing$ while both $A_-, A_+$ are nonempty, **no causal or randomized strategy can guarantee both futures without lookahead**; a single pre-closure branch bit suffices.
* If some $A_g = \varnothing$, even full lookahead cannot satisfy the task under current physical constraints.

In general, for finitely many feasible future branches, the minimum fixed-length advance message count equals the minimum cover number $m$ of preparation strategies covering all branches, requiring $\lceil \log_2 m \rceil$ bits.

---

## 2. Geometry and Three-Phase Protocol

With base $O = (0,0)$, elbow $E = (x,y)$, hand $H = (s, 2a)$ ($a = 1.5$), and unit link lengths, we reserve a 0.1 span margin on each two-link segment: $|E| \le L$ and $|E - H| \le L$ with $L = 1.9$. Starting symmetrically at $H = (0, 3)$, $E = (0, 1.5)$ (joint angles $\approx (2.294, -1.445, 1.445, -1.445)$ rad), three normalized phases proceed under smooth profile $3t^2 - 2t^3$:

1. Hand holds at $(0, 2a)$ while the lower layer moves $E$ linearly to a preparation pose; an elbow-only circular forbidden zone of radius $R = 0.75$ rests at the origin.
2. Hand holds while the forbidden zone rises from $(0,0)$ to $(0,a)$ and locks permanently.
3. Hand translates laterally to $(\pm P, 2a)$ while the witness strategy holds $E$ fixed (segment spans are convex in $s$, so endpoint satisfaction guarantees full-path satisfaction).

*Caveat*: In this early Stage 3 prototype, the forbidden zone constrains only the elbow point $E$ (not full link bodies); full 4-link body clearance is audited in `audit_patches/patch_stage3_4.py` and extended to 32–256 DOF in Stage 8 (`bifurcation/`).

---

## 3. Three Exact Geometric Thresholds

For $L - a < R < \min(a, \sqrt{L^2 - a^2})$, define

$$
h = \sqrt{L^2 - a^2}, \qquad d_* = \frac{h^2 - R^2}{2a}, \qquad b_* = \sqrt{R^2 - d_*^2}.
$$

1. **Fixed-height elbow bound**: Restricting $y = a$ requires $P + R \le h$, giving exact bound $P_0 = h - R$.
2. **Full lower-level autonomy bound (0-bit)**: Because $2a - L \le y \le L$ and $x = 0$ lies strictly inside the locked forbidden circle, continuous side-switching is impossible after Phase 2. Setting $d = y - a \ge 0$ (reflecting $d < 0$ to $|d|$ cannot hurt reach), feasibility requires $x \ge \sqrt{R^2 - d^2}$, $x^2 + (a+d)^2 \le L^2$, and $P + x \le \sqrt{L^2 - (a-d)^2}$, yielding $d \le d_*$ and
   $$
   P \le f(d) = \sqrt{L^2 - (a-d)^2} - \sqrt{R^2 - d^2} \le f(d_*) = P_1,
   $$
   attained at $E = (b_*, a + d_*)$ simultaneously for both left and right branches.
3. **1-bit advance-direction bound**: Total reach gives $P \le 2h = P_2$, attained at $E = (\sigma h, a)$ once direction $\sigma \in \{-1, +1\}$ is known.

| Range at $R = 0.75$ (rounded) | Lower-Level Action | Advance Info Required |
|---|---|---|
| $0 \le P \le 0.416190$ | Lateral shift only | None (0 bit) |
| $0.416190 < P \le 0.743280$ | Lateral shift + active elbow lift | None (0 bit) |
| $0.743280 < P \le 2.332381$ | Pre-closure side selection | 1 bit |
| $P > 2.332381$ | Reject commitment | Unsolvable even with direction |

When the rising obstacle center exceeds $c > L - R = 1.15$, no $x = 0$ passage remains in the feasible height band; escalation must occur strictly before this geometric closure deadline.

---

## 4. Verification and Counterexamples

Run `python3 -B autonomy.py` (requires NumPy and `verify.py`):
* Sweeps $R \in \{0.55, 0.65, 0.75, 0.85, 0.95\}$ and $P \in [0, 2.80]$ (step $0.01$): 1,405 combinations (210 lateral-only, 166 active-lift autonomous, 794 requiring 1-bit lookahead, 235 infeasible).
* Re-verifies 2,340 forward-kinematics trajectories (121 steps each): max hand error $\approx 1.65 \times 10^{-15}$, constraint tolerance $10^{-10}$, exact Phase 1–2 joint identity on all autonomous cases.
* Independent $1201 \times 1201$ elbow grid agrees within `0.002690` across all 5 radii.
* Two sharp counterexamples: $P = 0.60$ falsifies "fixed synergy failure implies escalation" (autonomous lift to $(0.7565, 1.7070)$ needs 0 bits); $P = 1.20$ falsifies "current collision clearance implies no escalation" (zero single-step residual still requires 1 advance bit before closure).
