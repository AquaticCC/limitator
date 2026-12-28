# Exact online token coloring of the bull graph

**Abstract.** In the token coloring game on the bull graph B, the adversary presents tokens one at a time and promises that the resulting graph is colorable with w colors. We show that the optimal worst-case palette has size w + floor((w + 4)/6). The proof uses three residual capacities and three intersection sizes. In the sufficient palette range we also characterize which partial colorings admit a strategy for every continuation allowed by the width promise.

## 1   The game and its three resources

In the model of Milans and Wigal [1], the host graph and the integer width w are known. Two tokens conflict if they occupy equal or adjacent vertices. Each token receives a color immediately and irrevocably. Vertices may receive repeated tokens. Let f(w,B) denote the least palette size sufficient for all plays of width at most w.

[Graph]

The five types x, y, z, A, B′ use respectively the resource sets {L}, {C}, {R}, {L,C}, {C,R}. Conflict means intersection. The three loads are clique sizes. Conversely, whenever all loads are at most w, color the A and B′ tokens with pairwise distinct colors, then color the singleton tokens independently at each resource with unused colors. Thus the width promise is exactly a bound of w on each load. We write B′ for the right joint type to distinguish it from the graph B.

**Theorem 1.** For every positive integer w, letting m = floor(w/2), we have

> f(w,B) = w + ceil(m/3) = w + floor((w + 4)/6).

Milans and Wigal [1, Corollary 9] obtained bounds of 7 floor(w/2)/3 and 3 ceil(w/2) and asked for the asymptotics of this case in their concluding section. The formula gives limiting ratio 7/6. We give a direct lower bound including odd widths, followed by a matching strategy.

## 2   Why spare colors are necessary

Suppose the palette has w + s colors. First present w − m copies each of x and z. At each end m + s colors remain. Let t denote the number of colors free at both ends. The center has not been used. The continuation with m copies each of A and B′ is legal and requires 2m different colors in the union of the two free sets. Hence t ≤ 2s.

Alternatively, play w − m copies of y. The center now has m + s free colors. Either m copies of A or m copies of B′ may follow. To be ready for both, at least m colors in the center must be free at each end separately. At least m − s of the center colors must therefore be free at both ends. Since no color is released, t ≥ m − s. Thus 3s ≥ m.

---

## 3   The residual state and its thresholds

Let a, b, c denote the remaining loads allowed at L, R, C, respectively, measured against w. With s spare colors, their free sets X, Z, Y have sizes a + s, b + s, c + s. Define I to be the colors free at L and C, and J those free at R and C. Use the counters

> i = |I|,     j = |J|,     t = |I ∩ J|,     u = i + j − t.

A state is winning if the current coloring can be extended online for every continuation satisfying the three load bounds. Put

> h = min(a + b, c),     m = min(a, b, c),
> d = min(2a, 2b, max(a,b), c),
> p = max(min(a,c), min(2a,h) − 2s),
> q = max(min(b,c), min(2b,h) − 2s),
> g = max(0, m − s, d − 3s).

**Theorem 2.** For s ≥ 1 and w ≤ 6s + 1, a partial coloring is winning if and only if

> i ≥ p,     j ≥ q,     u ≥ h,     t ≥ g.                       (1)

The conditions are necessary without the restriction on w. Each counter refers to a set of unused colors in a given partial coloring. The strategy uses the counts to select a category and then takes any color in that category.

**Example.** Take w = 7, s = 1 and (a,b,c) = (3,3,6). Suppose I and J are disjoint triples among the seven center colors. Each end also has the one color outside the center. Six joint tokens are possible now. After three center singletons, however, only four center colors remain. They cannot contain both triples. The intersection requirement t ≥ 2 detects this obstruction before any new token arrives.

## 4   Necessity from legal continuations

A run of joint tokens on either side alone forces i ≥ min(a,c) and j ≥ min(b,c). A total of h joint tokens can legally be presented, split between the sides, so u ≥ h. Reducing the center quota to m by singleton tokens forces the two joint sets to retain at least m colors each in a set of size m + s. This proves t ≥ m − s. Every further position reached by a winning strategy must itself be winning.

**The stronger bound on i.** If a ≥ c the first bound suffices. Otherwise reduce b by right singletons to b′ = min(a,b,c − a). The resulting position needs union size at least a + b′, with right set of size at most b′ + s and intersection at least b′ − s. Its left set has size at least a + b′ − 2s. Since a + b′ = min(2a,h) and sets only shrink, this proves i ≥ p. Symmetry gives j ≥ q.

**The stronger bound on t.** Assume a ≤ b by symmetry. Reduce the center quota to c′ = min(b,c) with center singletons. The right set must retain at least c′ colors, the left set at least min(2a,c′) − 2s. Their union is at most c′ + s. The remaining intersection is at least min(2a,c′) − 3s = d − 3s, as required.

---

## 5   Arithmetic of the thresholds

Throughout this section s ≥ 1 and 0 ≤ a,b,c ≤ w ≤ 6s + 1. All thresholds are nondecreasing in the three quotas. We will use the following inequalities and their left-right reflections.

> p ≤ min(a + s,h),      p > g if a,c > 0,                         (2)
> h + g ≤ a + s + q,                                               (3)
> p + q ≤ c + s + g.                                              (4)

**Proof of (2).** Both terms in p are at most h. The excess of min(2a,h) above a is at most floor(c/2), hence at most 3s. Thus p ≤ a + s. Also p ≥ m and p ≥ d − 2s since d ≤ min(2a,h). When a and c are positive, p is positive and strictly exceeds all three candidates defining g.

**Proof of (3).** For g = 0 use h ≤ a + min(b,c). For g = m − s use h + m − a ≤ min(h,2b), which follows from m ≤ a, m ≤ b and h ≤ a + b. The definition of q now gives (3).

The only remaining case is g = d − 3s > max(0,m − s). Then d > m + 2s. Since d ≤ 2m, we have m ≥ 2s + 1. We need h + d − a − 4s ≤ q. If a ≥ b, then d ≤ a, so the left side is bounded by c − 4s ≤ 2s + 1 ≤ q. If a < b, then d ≤ min(b,c) ≤ q and h − a − 4s ≤ 0. This proves (3).

**Proof of (4).** Assume a ≤ b. If p = min(a,c) = m, then q ≤ c and m ≤ s + g give the claim. Otherwise p = min(2a,h) − 2s and a < c, so m = a. If q = min(b,c), then

> p + q − c ≤ min(2a,b,c) − 2s = d − 2s ≤ g + s.

Indeed, after adding 2s the left side is at most both min(2a,c) and min(b,c). In the remaining case q ≤ c − 2s, while p ≤ a + s. Thus p + q − c ≤ m − s ≤ g.

## 6   How a move changes the counters

The four categories of colors free at C are those outside both joint sets, those only in I, those only in J, and those in both. Their respective sizes are c + s − u, i − t, j − t and t. At L the number of free colors outside I is a + s − i. The right side is symmetric.

The following changes to (i,j,t) summarize the choices. A shared color means a member of both I and J. A left singleton need only occupy L, so a color shared before that move remains in J. A joint token occupies two resources and always consumes a center color.

> x outside I, or y outside both sets        (0, 0, 0)
> x, y or A using I only                            (−1, 0, 0)
> x using a shared color                          (−1, 0, −1)
> y or A using a shared color                   (−1, −1, −1)

Reflect the first three rows for the right side. The last row also covers a right joint token using a shared color. The corresponding quota decreases occur at every resource used by the token.

For each legal token we exhibit a choice preserving (1). A prime denotes a threshold computed using the quotas after the token. By monotonicity, all primed thresholds are at most their previous values.

---

## 7   A strategy closed under every legal move

**Left singleton x.** Use a free left color outside I if one exists. No intersection count changes. Otherwise i = a + s. The new left count i − 1 is at least p′ by (2). If t > g′ choose a shared color. This decreases i and t by one, leaving j and u unchanged because the color remains available on the right.

If t = g′, then i > t by (2). Use a color in I only. This decreases i and u by one, leaving j and t unchanged. Applying (3) to the new quotas yields

> h′ ≤ a − 1 + s + q′ − g′ ≤ i − 1 + j − t = u − 1.

This covers both possibilities since t ≥ g ≥ g′. The right singleton z is symmetric.

**Center singleton y.** Use a free center color outside both sets if possible. Otherwise u = c + s. Regardless of the choice, u − 1 ≥ h′. If i ≤ p′ and j ≤ q′, then by (4)

> c + s = i + j − t ≤ p′ + q′ − g′ ≤ c − 1 + s,

a contradiction. Hence at least one side has slack. Use a color exclusive to a slack side if possible. If the left side has slack but i = t, then j = u = c + s > q′. The right side also has slack. The reflected case is identical. If neither slack side has an exclusive color, i = j = t = c + s. Use a shared color, which is possible since g′ ≤ p′ < i.

**Left joint token A.** The left and center quotas both decrease by one. Then h′ = h − 1 and p′ ≤ p − 1 by their formulas. A color in I only is sufficient whenever available. Otherwise i = t and j = u. Use a shared color. Both joint counts and the intersection decrease by one. Now j − 1 ≥ h − 1 = h′ ≥ q′, while t = i ≥ p > g ≥ g′ by (2). The union decreases by one as required. The right joint token B′ is symmetric.

These cases prove sufficiency by induction on a + b + c, completing Theorem 2. Initially i = j = t = u = w + s, so (1) holds by (2) and h ≤ w. Taking s = ceil(floor(w/2)/3) gives w ≤ 6s + 1. Width one is immediate with one color. Together with Section 2 this proves Theorem 1.

**Implementation.** Keep eight buckets indexed by the resources where a color remains free. Moving one label between buckets updates the counts in constant time on a word RAM with a free-list implementation. Explicit label storage is linear in the palette size. The proof uses no computational search.

## Reference

[1] K. G. Milans and M. C. Wigal. Online Coloring a Token Graph. Graphs and Combinatorics 36 (2020), 153–165. Numbering refers to arXiv:1712.08699 (2017), Theorem 4, Corollary 9 and Section 5. https://arxiv.org/abs/1712.08699
