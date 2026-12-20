# How much dimension does a five-coefficient collision cost?

For terminal well-formed weighted projective spaces with **common total weight**, the exact first maximum weight is **25,809** for five matched supported coefficients. With common dimension imposed it is **25,877**. The minimum common dimension at every weight cap through **26,000** follows a six-step law. It has 416 digits at the first possible cap and only 73 digits in the last interval.

For four matched coefficients the corresponding first caps are **1,692** and **1,712**. All witnesses below work without padding. Every minimizing pair differs at its next coefficient and is unique up to permutations and interchange within the specified problem.

## Statement

For a positive weight multiset with N elements and total H, the dimension is N−1 and the m-th positive supported coefficient is (mH)! divided by the product of (ma)! over the weights a, counting repetitions. Fix the number K of matched coefficients and a maximum permitted weight M. Exclude identical multisets. The following table is for K=5 with equal dimensions required. A step begins only when the relation rank, meaning kernel dimension, increases.

| Permitted M | Kernel dimension | Digits of the minimum dimension | Nonzero signed weight types | Integer box size | Candidates after sign bounds |
|---|---:|---:|---:|---:|---:|
| Up to 25,876 | 0 | No collision | — | — | — |
| 25,877–25,909 | 1 | 416 | 7,102 | 3 | 1 |
| 25,910–25,963 | 2 | 210 | 7,106 | 3 | 1 |
| 25,964–25,971 | 3 | 142 | 7,118 | 9 | 2 |
| 25,972–25,973 | 4 | 107 | 7,120 | 135 | 2 |
| 25,974–25,982 | 5 | 86 | 7,132 | 405 | 3 |
| 25,983–26,000 | 6 | 73 | 7,138 | 9,375 | 16 |

The common minimum dimension in the last interval is exactly

    1572435552240887294759466422301028243420711226014043885266867564986183088.

The file results.json contains every exact dimension, total weight, pair of heavy consecutive weights and coordinate certificate. The two dimension-changing first pairs minimize both dimensions simultaneously after fixing the sign convention for which side is first. Their dimension counts have 38 digits at K=4 and 420 digits at K=5. There is no claim about unequal total weights or caps beyond the table.

## 1. An integral linear problem

Let u_a be the signed difference of multiplicities, with a positive for the weight index. Equality of total weights is Σ a u_a=0. Equality of dimensions is Σ u_a=0. For common H the factorial numerators cancel. Unique factorization therefore makes the coefficient test exactly

    Σ_a v_p((ma)!) u_a = 0      for 1 ≤ m ≤ K and every prime p ≤ mM.

For an equal-dimension nonzero solution the two disjoint parts each have size ‖u‖₁/2. All positive realizations add the same multiset to both sides. Thus half the shortest nonzero integral ℓ¹ length minus one is a lower bound on dimension. Section 4 shows why every listed bound is attained.

To certify ranks, put y_a=Σ_{j≥a}u_j and y_{M+1}=0. This is an integral unimodular transformation. The row of any function f with f(0)=0 becomes its first differences. In the prime valuation rows the first differences count the thresholds ceil(j pᵉ/m), 1≤j≤floor(mM/pᵉ), including repetitions. If p²>mM and p≥m, the thresholds are distinct and have coefficient one. Singletons set a coordinate to zero. Two-term rows of equal absolute coefficients identify signed coordinates. An inconsistent sign cycle forces that component to zero over the rationals. After these substitutions, the smaller-prime rows, total row Σ y_a and optional count row y₁ are appended exactly. Each eliminated independent coordinate contributes one unit of rank. The remaining rank over the prime 2,147,483,647 is a lower bound for the rational rank.

| K | Equal dimensions imposed | M | Residual rank / columns | Total rank lower bound |
|---|---|---:|---:|---:|
| 4 | no | 1,691 | 245 / 245 | 1,691 |
| 4 | yes | 1,711 | 246 / 246 | 1,711 |
| 5 | no | 25,808 | 2,966 / 2,966 | 25,808 |
| 5 | yes | 25,876 | 2,978 / 2,978 | 25,876 |
| 5 | yes | 26,000 | 2,993 / 2,999 | 25,994 |

A smaller solution would extend by zeros. Each first cap adds just one column to a full-rank system, so the primitive witness generates its entire integer kernel. The exact witnesses supply the upper bounds on rank. The verifier tests their factorial products by an independent sieve, without the signed elimination.

## 2. Saturation and every intermediate cap

Let B have the six supplied rows of signed multiplicities at M=26,000. Every row satisfies every condition and the seven maximal minors of its first seven occupied columns have gcd one. The rows therefore span the rational kernel and form a basis of the full integral kernel. Indeed Cramer’s rule makes any denominator of a reduced coefficient divide every nonzero maximal minor. This avoids assuming that a short basis produced by a reduction algorithm is saturated.

For each interval [a,b], changes.json supplies a unimodular 6 by 6 matrix. Its last n transformed rows vanish above weight a, where n is the kernel dimension in the table. The other 6−n rows restrict to an invertible matrix on the columns indexed by the subsequent interval starts. These columns exceed b. Thus cancellation there forces the coefficients of all those 6−n rows to vanish. Exactly the same integral basis works throughout [a,b]. At the last step this also verifies that the kernel contains no weight above 25,983.

## 3. Exact minimization without numerical lattice assumptions

Write the active rows as a matrix E. For each row take its entrywise sign vector, including zero signs, and collect these in S. Put A=S Eᵀ and U equal to the smallest row ℓ¹ norm of E. For any integer column x giving a candidate no worse than U,

    ‖Ax‖∞ ≤ ‖Eᵀx‖₁ ≤ U,
    |xᵢ| ≤ U Σⱼ |(A⁻¹)ᵢⱼ|.

The replay verifies invertibility and the inverse over the rationals. It enumerates the entire integer box after rounding each bound down, retaining one of x and −x by making the first nonzero coordinate positive. It discards any point violating the first inequality and evaluates the original integral objective on every survivor. At rank six the radii are (2,2,2,2,2,1). Exactly 16 candidates survive. The third active row alone wins. The minimum is unique at every rank up to sign. The basis was found by lattice reduction, but this finite optimality proof uses only integer and rational arithmetic.

## 4. Why the primitive pairs are terminal

For the terminal age criterion see A. Kasprzyk, *Classifying terminal weighted projective space*, as cited in the repository. On each side two consecutive weights r,r+1 occur at least 2M times each, where here M is the largest weight of the pair. Any one deletion leaves coprime entries. Write t=k/H with 2≤k≤H−2, and let A(k) be the sum of the fractional parts of t times the weights.

For t<1/M nothing has wrapped and A(k)=k. If t>1−1/M, all terms in the complementary age are unwrapped and positive. Hence A(k)=N−(H−k)>N−H/M≥2, the last inequality following from the 2M copies of r≤M−1. Otherwise the difference of the fractional parts of (r+1)t and rt equals t or t−1, so

    A(k) ≥ 2M ( {rt} + {(r+1)t} ) ≥ 2M min(t,1−t) ≥ 2.

Applying the same bound to H−k gives A(k)≤N−2. Thus both systems meet the terminal criterion with no added weights. In particular equality in the dimension bound permits no common multiset. At a one-dimensional kernel any realization multiplies the primitive disjoint pair by a positive integer and adds a common multiset, proving simultaneous minimality there as well.

## Verification

Run **python certify.py** with Python 3.10 or newer to regenerate results.json. The standard-library check includes saturation, all six exhaustive optimizations, the direct coefficient comparisons and heavy-pair certificates. Run **python certify.py --ranks** with python-flint to regenerate ranks.log including the lower bounds. Both runs are necessary for the full certificate. No network is used.

The compressed JSON file stores decimal multiplicities in three primitive vectors and six rows of the equal-dimension K=5 basis. For any table row use its upper cap as key in changes.json, left-multiply the basis by that matrix, take the last n rows and combine them with the minimizer from results.json. Reverse the sign if the smallest occupied weight has negative coefficient. Its positive and negative parts are the two weight systems. Avoid expanding the multiplicities.
