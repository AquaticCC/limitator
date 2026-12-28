# How Many Joint Actions Can Two Commands Determine?

*Stage 2 Research Note — English Edition (Chinese original: [stage2_kinematic_limitator_zh.md](stage2_kinematic_limitator_zh.md); companion script: [verify.py](verify.py))*

## A Construction Placing SAC Forest Formulas, Constraint Design, and ATG Shared Indices in One Model

This note studies a four-link planar manipulator, then generalizes to an even number of joints $n \ge 4$. We treat the controller's virtual coupling graph as a design variable while the physical links remain serially connected. Only obstacle-free, joint-limit-free local kinematics are considered here. Throughout this early note, *SAC* refers to Synthetic Arithmetic Cohomology as conceptual motivation.

**Core assessment.** Under imposed constraints, two scalar commands can uniquely determine a family of high-dimensional joint actions. This claim splits into three independently testable questions: Is the mapping unique? Do the resulting actions suffice for the task? Which commands must each module share? These three questions are answered respectively by positive definiteness, the task Jacobian, and local-code identifiability.

---

## 1. Obtaining a Positive-Definite Coupling Matrix from SAC Data

Following the forest formula in the SAC I preprint, when the nonzero interaction graph is a forest,

$$
\chi(D) = \lambda \det M_D, \qquad (M_D)_{ii} = w_i, \quad (M_D)_{ij} = \sqrt{\mathcal{E}(p_{ij})},
$$

with a positive normalization constant $\lambda$. Letting $S$ be the diagonal sign matrix from a bipartition of the forest and setting $K = S M_D S$, every nonzero off-diagonal entry is negative. Strict diagonal dominance ensures positive definiteness of $K$. For single-axis width increments $t_i$, we have the exact identity $\chi(D_t)/\lambda = \det(K + \operatorname{diag} t)$.

In the concrete four-link prototype, assigning edge energy $1$ to retained edges and compensating vertex widths to $3$ yields $K_{ii} = 3$ and adjacent entries $-1$. Note that this uses the preprint's theorem purely as a parameter-construction premise: no zeros are computed, and control experiments do not imply arithmetic theorems.

### Why a Few Scalars Suffice for Inversion

Let $L, L_i, L_{ij}$ denote the Euler characteristics with no increment, unit increment at axis $i$, and unit increments at axes $i, j$. Setting $C = K^{-1}$, the matrix determinant lemma yields

$$
C_{ii} = L_i / L - 1, \qquad C_{ij} = \sqrt{(L_i L_j - L L_{ij}) / L^2},
$$

taking the positive square root because $K$ is a positive-definite M-matrix ($K^{-1} = s^{-1}\sum_{m \ge 0}(I - K/s)^m \ge 0$ entrywise). When the candidate graph is known to be a chain, at most $2n$ scalars (1 baseline, $n$ single-point, $n-1$ adjacent-pair measurements) suffice, since $C_{ik} = C_{ij} C_{jk} / C_{jj}$ for $i < j < k$ (from block row $A = \{1,\dots,j-1\}$ of $KC = I$). Offline identification probes ($2n$ measurements) must be accounted separately from the 2 online control commands.

---

## 2. How a 2-D Projection Uniquely Determines High-Dimensional Actions

Let $u$ be the joint-angle increment relative to a reference pose, with endpoint projection $P u = (u_1, u_n) = z$. The lower-level Limitator restricts admissible actions to

$$
P u = z, \qquad (K u)_I = 0, \qquad I = \{2, \dots, n-1\},
$$

minimizing virtual energy $\tfrac{1}{2} u^\top K u$ at fixed endpoints. Positive definiteness gives the unique solution $u = B z$, where $B_{\{1,n\}} = I_2$ and $B_I = -K_{II}^{-1} K_{I,\{1,n\}}$. Hence $P B = I_2$, and $B P u = u$ holds strictly on the constrained manifold. Any lower-level realization error obeys the online residual certificate

$$
\|u - B P u\|_2 \le \|(K u)_I\|_2 / \lambda_{\min}(K_{II}).
$$

In terms of the inverted compliance matrix $C = K^{-1}$, the action is directly given by

$$
u = C P^\top (P C P^\top)^{-1} z,
$$

requiring only the two endpoint columns of $C$ and a $2 \times 2$ inverse. For the four-link chain with $K_{ii} = 3$, $K_{12} = K_{34} = -1$, $K_{23} = -c$, the full-chain ($c=1$) and decoupled ($c=0$) Limitators are:

$$
B_1(a,b)^\top = \big(a,\; (3a+b)/8,\; (a+3b)/8,\; b\big)^\top, \qquad B_0(a,b)^\top = (a,\; a/3,\; b/3,\; b)^\top.
$$

---

## 3. When Tasks Are Preserved and When a New Direction Must Be Released

For four unit links at reference pose $q_0 = (0, \pi/2, 0, 0)$ with cumulative angles $\theta_i = \sum_{j \le i} q_j$, end-effector position $f(q) = \sum_i (\cos\theta_i, \sin\theta_i)$, and elbow horizontal coordinate $h(q) = \cos\theta_1 + \cos\theta_2$, direct differentiation gives

$$
J_f = \begin{pmatrix} -3 & -3 & -2 & -1 \\ 1 & 0 & 0 & 0 \end{pmatrix}, \qquad J_h = (-1, -1, 0, 0).
$$

Since $\det(J_f B_1) = 17/8$ and $\det(J_f B_0) = 5/3$, the inverse function theorem guarantees local exact reachability of any sufficiently small 2-D hand target under either interface (whereas at a stretched singular pose, adding commands cannot restore a lost first-order direction).

When the task expands to $(f, h)$, two columns can span at most two directions. Choosing $v = (0, 1, -1, -1)^\top$ satisfies $J_f v = 0$ and $J_h v = -1$, making $J [B_1, v]$ invertible and restoring local 3-task reachability via $u = B_1 z + s v$. The task level checks residual $r = \|(I - A A^+) d\|_2$ ($A = J B$) against threshold $10^{-8}$ and releases direction $v$ only when the restricted interface cannot achieve $d$.

---

## 4. How ATG Enters the Same Model and Its Boundaries

Placing four control modules at collinear coordinates $0, 1, 2, 3$ and restricting binary inputs $a, b \in \{0, 1\}$ with one-hot local action labels defines the finite action-table tensor $T_B = \sum_{a,b \in \{0,1\}} \bigotimes_{i=1}^4 e_{(Bz)_i}$. Because nodes 2 and 3 uniquely identify $(a,b)$ under $B_1$, local basis permutation yields

$$
T_{B_1} \cong D_{\{1,2,3\}}(2) \otimes D_{\{2,3,4\}}(2), \qquad T_{B_0} \cong D_{\{1,2\}}(2) \otimes D_{\{3,4\}}(2),
$$

with collinear shared-index weights $2+2 = 4$ vs. $1+1 = 2$ (matching cut-rank log sums $\log_2 2 + \log_2 4 + \log_2 2 = 4$ vs. $1 + 0 + 1 = 2$).

**Boundaries.** This lower bound applies specifically to the discrete one-hot table tensor; it does not directly prove halved communication or runtime for central broadcast or continuous control.

---

## 5. Generalization to Even $n \ge 4$ and Edge-Pruning Deviation

For even $n \ge 4$ at $(0, \pi/2, 0, \dots, 0)$, the full-chain recurrence gives

$$
u_i = \frac{\sinh((n-i)t)}{\sinh((n-1)t)} a + \frac{\sinh((i-1)t)}{\sinh((n-1)t)} b, \qquad \cosh t = 3/2.
$$

Cutting the middle edge halves the exact one-hot shared-index weight from $2(n-2)$ to $n-2$ while keeping $\det(J_f B) > 0$. However, the physical coupling coefficient from joint $1$ to joint $n-1$ decays exponentially ($1.20\times 10^{-6}$ at $n=16$, $2.47\times 10^{-13}$ at $n=32$, $1.04\times 10^{-26}$ at $n=64$), motivating the Stage 2 edge-pruning audit in `audit_patches/patch_stage1_2.py`.

---

## 6. Numerical Verification

Run `python3 -B verify.py` (requires NumPy). Testing 360 equiangular hand targets of radius $0.01$ (and a second set adding alternating $\pm 0.01$ elbow offsets, residual threshold $10^{-8}$, max 20 iterations):

| Interface | Hand-Only | Hand + Elbow | Mean Joint Norm (Hand-Only, rad) |
|---|---:|---:|---:|
| 2-D Full Chain | 360/360 | 0/360 | 0.015659 |
| 2-D Decoupled | 360/360 | 0/360 | 0.018080 |
| Fixed 3-D | 360/360 | 360/360 | 0.015642 |
| 4-D Direct Solve | 360/360 | 360/360 | 0.008519 |
| Full Chain + Residual Release | 360/360 | 360/360 | 0.015659 |

The adaptive interface releases direction $v$ 0/360 times on hand-only targets and 360/360 times on hand+elbow targets. The Limitator reduces upper-level command dimension without reducing single-step iteration counts, and slightly increases joint-norm expenditure.
