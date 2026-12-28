# Judging Lower-Level Autonomy from Few Measurements

*Stage 4 Research Note — English Edition (Chinese original: [stage4_lowdim_measurement_zh.md](stage4_lowdim_measurement_zh.md); companion script: [lowdim.py](lowdim.py))*

Continuing [stage3_elbow_autonomy_en.md](stage3_elbow_autonomy_en.md), this note uses an exact analytical model to separate three distinct questions: how much internal state must be sensed, how many modules must be inspected, and when upper-level branch selection becomes unavoidable.

---

## 1. Extended Model with Asymmetric Reciprocation and Virtual Elastic Network

Retaining the four-link arm ($a = 1.5, L = 1.9$, elbow $E = (x, a+d)$, hand $H = (s, 2a)$, locked elbow forbidden zone of radius $R$ at $(0,a)$), we now allow **arbitrary continuous back-and-forth hand motion** over an asymmetric interval $[-P_-, P_+]$ starting from $s = 0$.

To test whether a single scalar port response summarizes high-dimensional internal constraints, we attach a virtual elastic coordination network $u \in \mathbb{R}^n$ with port coordinate $u_j = d$ and instantaneous quadratic budget $\tfrac{1}{2} u^\top K u \le B$ ($K \succ 0$).

---

## 2. Single-Scalar Port Compliance $G$ (SAC Single-Point Inversion Structure)

For a positive-definite forest coupling matrix $K = S M_D S$, incrementing the width of port $j$ by 1 gives determinants $D = \det K$ and $D_j = \det(K + e_j e_j^\top)$. By the matrix determinant lemma, the ratio directly isolates the scalar port compliance:

$$
G = D_j / D - 1 = e_j^\top K^{-1} e_j.
$$

In engineering terms, $G$ is simply the steady-state equilibrium response to unit port excitation—requiring no full matrix inversion. By Lagrange multipliers,

$$
u^*(d) = \frac{K^{-1} e_j}{G} d, \qquad \min_{u_j = d} \frac{u^\top K u}{2} = \frac{d^2}{2G}.
$$

Thus deciding whether lift height $d$ fits within budget $B$ depends on the entire $n$-variable network strictly through the single scalar $G$. (For the 4-node chain with diagonal 3, off-diagonal $-1$, port $j=2$: $D = 55, D_j = 79, G = 24/55$.)

---

## 3. Exact Autonomy Criterion for Arbitrary Continuous Reciprocation

Define

$$
h = \sqrt{L^2 - a^2}, \qquad d_* = \frac{h^2 - R^2}{2a}, \qquad d_0 = \min(d_*, \sqrt{2 B G}), \qquad b = \sqrt{R^2 - d_0^2},
$$

and opposite-side / same-side limits $A = \sqrt{L^2 - (a - d_0)^2} - b$, $C = 2h$. Right-side preparation covers $[-A, C]$; left-side covers $[-C, A]$. Allowing the lower layer to pick its side, arbitrary continuous reciprocation over $[-P_-, P_+]$ is autonomous **if and only if**

$$
m = \min\big\{C - \max(P_-, P_+),\; A - \min(P_-, P_+)\big\} \ge 0.
$$

**Sufficiency (state-feedback control law).** Prepare on the right to $(b, a + d_0)$. After obstacle closure, set

$$
t = \operatorname{clip}(s / b, 0, 1), \qquad d = (1-t) d_0, \qquad x = (1-t)\sqrt{R^2 - d^2} + t\sqrt{L^2 - (a+d)^2},
$$

keeping $E = (b, a+d_0)$ for $s \le 0$ and $E = (h, a)$ for $b \le s \le C$, with $u = u^*(d)$ (mirror for left preparation). Because this law depends only on current $s$, it handles arbitrary unknown turnarounds and repetition counts.

---

## 4. Failure Taxonomy and Measurement Uncertainty

* **Example showing max-distance insufficiency**: At $R = 0.75, B = 0.02, G = 24/55$, we have $A = 0.580399, C = 2.332381$. Interval $[-0.30, 1.20]$ is autonomous (right side), whereas $[-0.60, 0.60]$ loses any common preparation side despite having a smaller maximum excursion.
* **Three failure modes when no common side exists**: (1) target exceeds $C$; (2) a single trajectory crosses both $-A$ and $+A$ (unsolvable even with 1 bit); (3) separate branches need opposite sides (1 bit suffices).
* **Interval certification under uncertain $(G, R)$**: Since $A$ is non-decreasing in $G$ and non-increasing in $R$, bounds $[G_l, G_u]$ and $[R_l, R_u]$ give $[A_l, A_u] = [A(G_l, R_u), A(G_u, R_l)]$; escalate local inspection when $p = \min(P_-, P_+) \in [A_l, A_u]$ instead of prematurely escalating to the upper layer.

---

## 5. Adaptive Hierarchical Scope Selection on Chains

On an arbitrary-length chain with $k_i \ge 3$ and off-diagonal $-1$ (port at node 2), eliminating the tail requires passing only one scalar upward per level:

$$
r_i = \frac{1}{k_i - r_{i+1}}, \qquad r_{n+1} = 0, \qquad G = \frac{1}{k_2 - 1/k_1 - r_3}.
$$

Uninspected chain tails satisfy $0 \le r \le \rho = (3 - \sqrt{5})/2$; each additional node contracts the interval width by at most $\rho^2 \approx 0.146$. Dynamic programming $V(i) = \min_{j > i}\{N_i(c + j - i) + V(j)\}$ optimizes cumulative batch inspection levels on a 4,096-variable virtual chain:

| 4,096-Variable Virtual Chain (2 nodes cached) | Fixed Overhead $c = 1$ | Overhead $c = 10$ | Overhead $c = 100$ |
|---|---|---|---|
| Uniform lateral demand on $[0, 1]$ | $2 \to 3 \to 4 \to 5$ | $2 \to 4 \to 5$ | $2 \to 5$ |
| Concentrated demand on $[0.580, 0.581]$ | $2 \to 4 \to 5 \to 6 \to 7 \to 8 \to 9$ | $2 \to 5 \to 7 \to 9$ | $2 \to 6 \to 9$ |

---

## 6. Verification Summary

Run `python3 -B lowdim.py` (requires NumPy, `verify.py`, `autonomy.py`, and `autonomy_sweep.csv`):
* **Regression**: Setting $B = 0.2$ recovers all 1,405 Stage 3 classifications with 100% match.
* **Reciprocation trajectories**: 1,200 post-closure continuous back-and-forth trajectories (301 samples each) verify spans, clearance, budget, and forward kinematics with max hand error $\approx 1.73 \times 10^{-15}$.
* **Chain recursion**: 50 heterogeneous chains match dense solves within $\approx 5.55 \times 10^{-17}$.
