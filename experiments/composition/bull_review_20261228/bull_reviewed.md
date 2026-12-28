# Exact online token coloring of the bull graph

**Abstract.** In the token coloring game on the bull graph B, the adversary presents tokens one at a time and promises that the token graph is colorable with w colors. We show that the optimal worst-case palette has size w + floor((w + 4)/6). The limiting ratio is 7/6. The strategy uses three residual capacities and three intersection sizes. In the sufficient palette range we also characterize which partial colorings admit a strategy for every continuation allowed by the width promise.

## 1   The game and its three resources

In the model of Milans and Wigal [1], the host graph and the integer width w are known. Two tokens conflict if they occupy equal or adjacent vertices. Each token receives a color immediately and irrevocably. Vertices may receive repeated tokens. Let f(w,B) denote the least palette size sufficient for all plays of width at most w.

[Graph]

The five types x, y, z, A, B′ use respectively the resource sets {L}, {C}, {R}, {L,C}, {C,R}. Conflict means intersection. All tokens using a given resource form a clique. Conversely, whenever all loads are at most w, color the A and B′ tokens with pairwise distinct colors, then color the singleton tokens independently at each resource with unused colors. Thus the width promise is exactly a bound of w on each load. We write B′ for the right joint type to distinguish it from the graph B.

**Theorem 1.** For every positive integer w, letting k = floor(w/2), we have

> f(w,B) = w + ceil(k/3) = w + floor((w + 4)/6).

Milans and Wigal [1, Corollary 9] obtained bounds of 7 floor(w/2)/3 and 3 ceil(w/2) and asked for the asymptotics of this case in their concluding section. For even widths, their lower bound rounded up already gives our answer. At odd widths our bound adds one color to their displayed lower bound rounded up. The main step is a matching strategy for every width.

## 2   Why spare colors are necessary

At least w colors are necessary by repetition at x. Fix a palette of w + s colors with integer s ≥ 0. Any strategy using at most this many colors can rename them in order of first appearance. First present w − k copies each of x and z. At each end k + s colors remain. Let t denote the number of colors free at both ends. The center has not been used. The continuation with k copies each of A and B′ is legal and requires 2k different colors in the union of the two free sets. Hence t ≤ 2s.

Alternatively, play w − k copies of y. The center now has k + s free colors. Either k copies of A or k copies of B′ may follow. To be ready for both, at least k colors in the center must be free at each end separately. At least k − s of the center colors must therefore be free at both ends. Since no color is released, t ≥ k − s. Thus 3s ≥ k.

---

## 3   The residual state and its thresholds

Fix any proper coloring of the tokens already played under the width promise. Let a, b, c denote the remaining loads allowed at L, R, C, respectively, measured against w. With s spare colors, their free sets X, Z, Y have sizes a + s, b + s, c + s. Define I to be the colors free at L and C, and J those free at R and C. Use the counters

> i = |I|,     j = |J|,     t = |I ∩ J|,     u = i + j − t.

A state is winning if the current coloring can be extended online by one causal strategy for all continuations satisfying the three load bounds. Future loads are measured independently of the current color assignments. Put

> h = min(a + b, c),     m = min(a, b, c),
> d = min(2a, 2b, max(a,b), c),
> p = max(min(a,c), min(2a,h) − 2s),
> q = max(min(b,c), min(2b,h) − 2s),
> g = max(0, m − s, d − 3s).

**Theorem 2.** For integers s ≥ 1 and w ≤ 6s + 1, a proper partial coloring with all three loads at most w is winning if and only if

> i ≥ p,     j ≥ q,     u ≥ h,     t ≥ g.                       (1)

The conditions are necessary without the restriction on w. Each counter refers to a set of unused colors in a given partial coloring. The strategy uses the counts to select a category and then takes any color in that category.

**Example.** Take w = 7, s = 1 and (a,b,c) = (3,3,6). Suppose I and J are disjoint triples among the seven center colors. Each end also has the one color outside the center. Six joint tokens are possible now. After three center singletons, however, only four center colors remain. They cannot contain both triples. The intersection requirement t ≥ 2 detects this obstruction before any new token arrives.

## 4   Necessity from legal continuations

A run of joint tokens on either side alone forces i ≥ min(a,c) and j ≥ min(b,c). First min(a,h) left and then h − min(a,h) right joint tokens form a legal sequence, so u ≥ h. Reducing the center quota to m by singleton tokens forces the two joint sets to retain at least m colors each in a set of size m + s. This proves t ≥ m − s. Every further position reached by a winning strategy must itself be winning.

**The stronger bound on i.** If a ≥ c the first bound suffices. Otherwise reduce b by right singletons to b′ = min(a,b,c − a). The resulting position needs union size at least a + b′, with right set of size at most b′ + s and intersection at least b′ − s since b′ ≤ min(a,c). Its left set has size at least a + b′ − 2s. Since a + b′ = min(2a,h) and sets only shrink, this proves i ≥ p. Symmetry gives j ≥ q.

**The stronger bound on t.** Assume a ≤ b by symmetry. Reduce the center quota to c′ = min(b,c) with center singletons. The right set must retain at least c′ colors, the left set at least min(2a,c′) − 2s. Their union is at most c′ + s. The remaining intersection is at least min(2a,c′) − 3s = d − 3s, as required.

---

## 5   A capacity lemma

Assume s ≥ 1 and 0 ≤ a,b,c ≤ w ≤ 6s + 1. Write α = min(a,c), β = min(b,c). We claim the following bounds and their left-right reflections.

> g ≤ p ≤ min(α + s,h),     with g < p if α > 0,                    (2)
> h + g ≤ α + s + q,                                                (3)
> p + q ≤ h + s + g.                                                (4)

**Proof.** By symmetry take α ≤ β. We have m = α and d = min(2α,β) because min(max(a,b),c) = β and β ≤ c. As β ≤ h ≤ α + β, the quantity δ = α + β − h lies in [0,α]. For 0 ≤ v ≤ h write E(v) = max(0, min(v,h − v) − 2s). The thresholds satisfy

> p = α + E(α),     q = β + E(β),     E(β) = max(0, α − δ − 2s).

Indeed min(2a,h) = min(2α,h), and h − β = α − δ ≤ β. For integer v, we have min(v,h − v) ≤ floor(h/2) ≤ 3s. Thus E(v) ≤ s. This gives the upper bounds in (2), since E(v) ≤ h − v. Also p ≥ α and p ≥ d − 2s since h ≥ β ≥ d. Hence p exceeds every candidate for g if α > 0. If α = 0, then g = p = 0. The same argument for q uses q ≥ β ≥ d, with strictness when β > 0.

As α − δ ≤ min(α,β − δ), we have E(β) ≤ E(α). In (3) and its reflection, the smaller of the two right sides minus h is therefore

> s + δ + E(β) = max(s + δ, α − s).

This dominates 0 and α − s. If d − 3s > α − s, then 2α ≥ d > α + 2s forces α ≥ 2s + 1. Hence d ≤ β = h − α + δ ≤ 4s + δ. This covers the last candidate for g.

For (4), p + q − h = δ + E(α) + E(β). If E(β) > 0, the expression is α − 2s + E(α) ≤ α − s ≤ g. If both bonuses vanish it is δ ≤ α ≤ g + s. Otherwise E(β) = 0 and E(α) > 0. Then

> δ + E(α) = min(α + δ, β) − 2s ≤ d − 2s ≤ g + s.

This proves the lemma. All four thresholds are nondecreasing in each quota by their original definitions. When a legal request arrives, primes denote thresholds computed from the new quotas. In particular, p′ ≤ p, q′ ≤ q, h′ ≤ h and g′ ≤ g.

## 6   How a move changes the counters

The four categories of colors free at C are those outside both joint sets, those only in I, those only in J, and those in both. Their respective sizes are c + s − u, i − t, j − t and t. At L the number of free colors outside I is a + s − i. The right side is symmetric.

The quotas and counters therefore determine availability of each relevant category. In a category with several colors, any of them may be used. A left singleton occupying a shared color removes it from I but leaves it in J. A joint token always consumes a center color. The updates below give the changes to (i,j,t,u), with the right-hand versions obtained by reflection.

> x outside I, or y outside I and J                            (0, 0, 0, 0)
> x, y or A using a color in I only                           (−1, 0, 0, −1)
> x using a shared color                                         (−1, 0, −1, 0)
> y or either joint type using a shared color             (−1, −1, −1, −1)

---

## 7   A strategy closed under every legal move

**Left singleton x.** Use a free left color outside I if one exists. No intersection count changes. Otherwise i = a + s. The new left count i − 1 is at least p′ by (2). If t > g′ choose a shared color. This decreases i and t by one, leaving j and u unchanged because the color remains available on the right.

If t = g′, then i = a + s > t. Indeed g < p ≤ i when c > 0, and g = 0 when c = 0. Use a color in I only. This decreases i and u by one, leaving j and t unchanged. Applying (3) with min(a − 1,c) ≤ a − 1 gives

> h′ ≤ a − 1 + s + q′ − g′ ≤ i − 1 + j − t = u − 1.

This covers both possibilities since t ≥ g ≥ g′. The right singleton z is symmetric.

**Center singleton y.** Use a free center color outside both sets if possible. Otherwise u = c + s. Regardless of the choice, u − 1 ≥ h′. If i ≤ p′ and j ≤ q′, then by (4) and h′ ≤ c − 1

> c + s = i + j − t ≤ p′ + q′ − g′ ≤ c − 1 + s,

a contradiction. Hence at least one side has slack. Use a color exclusive to a slack side if possible. If the left side has slack but i = t, then j = u = c + s > q′. The right side also has slack. The reflected case is identical. If neither slack side has an exclusive color, i = j = t = c + s. Use a shared color, which is possible since g′ ≤ p′ < i.

**Left joint token A.** The left and center quotas both decrease by one. Then h′ = h − 1. The term min(a,c) drops by one, and min(2a,h) drops by at least one, so p′ ≤ p − 1. A color in I only is sufficient whenever available. Otherwise i = t and j = u. Use a shared color. Both joint counts and the intersection decrease by one. Now j − 1 ≥ h − 1 = h′ ≥ q′, while t = i ≥ p > g ≥ g′ by (2). The union decreases by one as required. The right joint token B′ is symmetric.

Every move decreases a + b + c, and at zero there is nothing to play. Induction proves sufficiency and completes Theorem 2.

**Proof of Theorem 1.** For w = 1 no two conflicting tokens can be presented, so one color suffices. For w ≥ 2, put s = ceil(floor(w/2)/3). Then s ≥ 1 and floor(w/2) ≤ 3s, so w ≤ 6s + 1. Initially i = j = t = u = w + s, so (1) holds by (2) and h ≤ w. Theorem 2 gives the matching upper bound. For w = 6r + j with 0 ≤ j ≤ 5, the required s equals r for j = 0,1 and r + 1 otherwise. This is floor((w + 4)/6), completing the proof.

## 8   Why the width hypothesis matters

**Sharp range of the characterization.** The restriction w ≤ 6s + 1 in Theorem 2 is exact for a criterion valid at every position for a fixed palette. With the initial quotas a = b = c = w we have p = q = h = w and g ≤ w. Thus (1) holds initially for every s ≥ 0. For w ≥ 6s + 2, however, the two continuations of Section 2 force 3s ≥ floor(w/2) ≥ 3s + 1, a contradiction. In particular, the empty position at w = 8 with nine colors is a false positive if the width restriction is omitted.

---

## 9   Algorithm and equivalent models

**Information used by the strategy.** The decision is which category to use. To retrieve a color, keep eight lists indexed by the subset of resources where a color is free. One move changes the list of one color and updates a constant number of counters. With a word large enough to store a color index, each move takes constant time on a word RAM after linear initialization. The lists use linear space in the palette size.

**Example of the strategy.** Suppose w = 8 and s = 2. After four x and four z tokens, if exactly two colors are free at both ends then i = j = 6, t = 2, u = 10. The next center singleton has no color outside the union. Taking a color in I only gives (i,j,t,u) = (5,6,2,9), with new thresholds (p,q,g,h) = (4,4,2,7). Using a shared color instead would reduce t to 1, losing the guarantee.

**An equivalent edge-coloring model.** Start with a path L, C, R. Attach a private leaf to each of its three vertices. Each token is an edge of one of the five resulting types. Repeated arrivals of a type create parallel edges, and conflicts are exactly incidence. Theorem 1 therefore also gives the optimal palette for online edge coloring of these multigraphs when the supporting tree and degree promise are known.

## 10   Related work

The token game on a fixed host [1] is an incremental multicoloring problem. The width w is a promise on every play and need not be attained. In particular, the strategy does not receive a prediction of the final request counts.

Chrobak, Jeż and Sgall [2] study asymptotic competitive ratios for incremental frequency allocation on bipartite graphs and use intersecting set families. Christ, Favrholdt and Larsen [3] examine how advice changes multicoloring performance on paths and hexagonal graphs. Here the host contains a triangle and both players know w at the outset. The question is the exact palette for this one host and the full set of winning partial colorings in the sufficient palette range.

## References

[1] K. G. Milans and M. C. Wigal. Online Coloring a Token Graph. Graphs and Combinatorics 36 (2020), 153–165. DOI 10.1007/s00373-019-02125-z. The numbering and open question refer to arXiv:1712.08699, Corollary 9 and Section 5.

[2] M. Chrobak, Ł. Jeż and J. Sgall. Better bounds for incremental frequency allocation in bipartite graphs. Theoretical Computer Science 514 (2013), 75–83. DOI 10.1016/j.tcs.2012.05.020. arXiv:1102.3393.

[3] M. G. Christ, L. M. Favrholdt and K. S. Larsen. Online multi-coloring with advice. Theoretical Computer Science 596 (2015), 79–91. DOI 10.1016/j.tcs.2015.06.044. arXiv:1409.1722.
