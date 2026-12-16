# SCS 2212 — Design & Analysis of Algorithms (DAA Special Edition: Test 1, Test 2 & Mguni Care Package)

> **Course:** `SCS 2212 — Algorithms Design & Analysis` • **Sources:** Official In-Class Test 1 (22 June 2026), Official In-Class Test 2 (9 Nov 2026), and 26 Non-Repetitive High-Yield Archetypes from *The Mguni Care Package™* (Parts A–F). Every calculation, Strassen product, recursion tree, Dijkstra trace, and greedy solution is Python-verified.

---

## Q71 — [DAA Special • Test 1] ★ Special: Test 1 (2026) (25 Marks)

**Prompt:**

[TEST 1 — Q1 (25 Marks): ZUPCO's Loading Function]
ZUPCO's loading algorithm takes f(n) = 3n² log n + 5n + 10 steps for n passengers.
(a) State the formal definitions of Big-O, Big-Omega, and Big-Theta, giving the inequality for each and the meaning of the constants c (or c₁, c₂) and k (n₀). [3+3+4]
(b) Apply the three rules of time complexity to f(n). [3]
(c) Find O(n) class — prove f(n) = O(n² log n) by choosing suitable constants c and k. [5]
(d) Show that f(n) is NOT O(n). [5]
(e) Recommend whether ZUPCO should worry about the constant 3, and justify your answer. [2]

### Step 1 — (a) Formal Definitions of Big-O, Big-Ω, and Big-Θ [10]
• Big-O (Upper Bound) [3]: f(n) = O(g(n)) iff there exist positive constants c > 0 and k ≥ 1 (or n₀ ≥ 1) such that 0 ≤ f(n) ≤ c·g(n) for all n ≥ k.
• Big-Omega (Lower Bound) [3]: f(n) = Ω(g(n)) iff there exist positive constants c > 0 and k ≥ 1 such that 0 ≤ c·g(n) ≤ f(n) for all n ≥ k.
• Big-Theta (Tight Bound) [4]: f(n) = Θ(g(n)) iff there exist positive constants c₁ > 0, c₂ > 0, and k ≥ 1 such that 0 ≤ c₁·g(n) ≤ f(n) ≤ c₂·g(n) for all n ≥ k.
• Meaning of constants: c (or c₁, c₂) is a positive constant scaling factor that absorbs hardware speed and fixed overhead; k (n₀) is the input-size threshold beyond which the asymptotic bound holds permanently.

### Step 2 — (b) Applying the Three Rules of Time Complexity [3]
Given f(n) = 3n² log n + 5n + 10:
1. Identify dominant term (drop lower-order terms): n² log n dominates n and 1 → keep 3n² log n.
2. Drop multiplicative constants: drop 3 → n² log n.
3. Drop additive constants: 10 already dropped → Final class: O(n² log n).

### Step 3 — (c) Formal Proof that f(n) = O(n² log n) with Explicit c and k [5]
For all n ≥ 2 (so log₂ n ≥ 1):
• 3n² log n ≤ 3n² log n
• 5n ≤ 5n² log n   (since n ≥ 2 ⇒ n² log n ≥ 2n > n)
• 10 ≤ 10n² log n  (since n² log n ≥ 4 ≥ 1)
Adding all three inequalities:
  f(n) = 3n² log n + 5n + 10 ≤ (3 + 5 + 10)·n² log n = 18·n² log n   for all n ≥ 2.
Therefore choose c = 18 and k = 2 (check at n = 2: f(2) = 12 + 10 + 10 = 32 ≤ 18 × 4 × 1 = 72 ✓). Hence f(n) = O(n² log n).

### Step 4 — (d) Proof by Contradiction that f(n) is NOT O(n) [5]
Suppose for contradiction that f(n) = O(n). Then there exist c > 0 and k ≥ 1 such that for all n ≥ k:
  3n² log n + 5n + 10 ≤ c·n.
Since 5n + 10 > 0, this implies 3n² log n ≤ c·n ⇒ 3n log n ≤ c for all n ≥ k.
However, as n → ∞, 3n log n grows without bound — specifically, pick n = max(k, ⌈c⌉ + 2); then 3n log n > c, contradicting 3n log n ≤ c!
Therefore no such constants (c, k) exist, so f(n) ≠ O(n).

### Step 5 — (e) Should ZUPCO Worry About the Constant 3? [2]
• NO — for large passenger volumes, ZUPCO should NOT prioritise cutting the constant 3. Changing 3n² log n to n² log n only gives a fixed 3× speedup, whereas the quadratic-logarithmic growth n² log n explodes as n grows. ZUPCO should instead focus on moving to a better asymptotic class (e.g., O(n log n) or O(n)).

**Final Answer:** f(n) = O(n² log n) with c = 18, k = 2 (log₂ n ≥ 1); f(n) ≠ O(n) by contradiction (3n log n unbounded); ZUPCO should optimize the n² log n growth class, not the constant 3.

> **Exam Tip:** Always pick k = 2 (NOT k = 1!) whenever log n appears in a proof, because log₂(1) = 0 would make n² log n = 0 and break the inequality!

---

## Q72 — [DAA Special • Test 1] ★ Special: Test 1 (2026) (25 Marks)

**Prompt:**

[TEST 1 — Q2 (25 Marks): TM Pick n Pay Price List]
TM must order n shelf prices. The method repeatedly finds the smallest remaining price and swaps it into the next front position (Selection Sort).
(a) Write the pseudo-code for this algorithm. [8]
(b) State the input and output of your algorithm. [3]
(c) State its time complexity, with working. [5]
(d) State the maximum number of swaps for n prices. [4]
(e) Recommend whether TM should use it on a price list that is already nearly in order, and justify. [5]

### Step 1 — (a) Selection Sort Pseudo-Code [8]
Algorithm SelectionSort(prices[0..n-1], n):
  for i = 0 to n - 2:
      minIndex = i
      for j = i + 1 to n - 1:
          if prices[j] < prices[minIndex]:
              minIndex = j
      if minIndex != i:
          swap(prices[i], prices[minIndex])
  return prices

### Step 2 — (b) Input and Output [3]
• Input: An array/list `prices[0..n-1]` of n numeric shelf prices (n ≥ 1).
• Output: The same n shelf prices rearranged in ascending (non-decreasing) order: prices[0] ≤ prices[1] ≤ … ≤ prices[n−1].

### Step 3 — (c) Time Complexity with Full Summation Working [5]
For each outer pass i (from 0 to n−2), the inner loop compares (n − 1 − i) remaining elements:
• i = 0 → n − 1 comparisons
• i = 1 → n − 2 comparisons
• …
• i = n − 2 → 1 comparison
Total comparisons: T(n) = (n − 1) + (n − 2) + … + 1 = n(n − 1) / 2 = ½n² − ½n.
Applying the 3 rules (drop lower-order −½n and constant ½): T(n) = Θ(n²) (and O(n²)) in best, average, and worst cases.

### Step 4 — (d) Maximum Number of Swaps [4]
• At most 1 swap occurs per outer loop iteration (i = 0 to n − 2).
• Therefore the maximum number of swaps is (n − 1), i.e., O(n) swaps.

### Step 5 — (e) Recommendation for a Nearly-Sorted Price List [5]
• Recommendation: DO NOT use Selection Sort on a nearly-sorted price list — use Insertion Sort instead.
• Justification: Selection Sort is NOT adaptive; even when prices are already almost sorted, it still scans the entire unsorted tail every pass, performing all n(n−1)/2 = Θ(n²) comparisons. Insertion Sort detects sorted prefixes immediately and runs in O(n) linear time on nearly-sorted lists.

**Final Answer:** Selection Sort: T(n) = n(n−1)/2 = Θ(n²) comparisons in ALL cases; max swaps = n − 1. Do NOT use for nearly-sorted lists — recommend Insertion Sort (O(n) on nearly-sorted data).

> **Exam Tip:** Identify the algorithm by name ('Selection Sort') immediately from the clue 'repeatedly finds the smallest remaining and swaps it to the front'!

---

## Q73 — [DAA Special • Test 1] ★ Special: Test 1 (2026) (25 Marks)

**Prompt:**

[TEST 1 — Q3 (25 Marks): CBZ Matrix Encryption (Strassen's Method)]
CBZ encrypts with A × B = C using Strassen's method, where:
A = [[2, 3], [4, 5]]   and   B = [[6, 7], [8, 9]]
(a) State the number of multiplications for a 2×2 product by the standard method and by Strassen's. [3]
(b) State the seven formulas M₁ to M₇. [7]
(c) State the formulas for C₁₁, C₁₂, C₂₁, and C₂₂. [4]
(d) Calculate M₁ to M₇ for A and B. [7]
(e) Calculate the four quadrants of C. [4]

### Step 1 — (a) Multiplication Count Comparison [3]
• Standard 2×2 matrix multiplication: 8 scalar multiplications (and 4 additions).
• Strassen's 2×2 method: 7 scalar multiplications (trading 1 multiplication for 18 additions/subtractions).

### Step 2 — (b) Strassen's Seven Formulas M₁ to M₇ [7]
• M₁ = (A₁₁ + A₂₂)(B₁₁ + B₂₂)
• M₂ = (A₂₁ + A₂₂)·B₁₁
• M₃ = A₁₁·(B₁₂ − B₂₂)
• M₄ = A₂₂·(B₂₁ − B₁₁)
• M₅ = (A₁₁ + A₁₂)·B₂₂
• M₆ = (A₂₁ − A₁₁)(B₁₁ + B₁₂)
• M₇ = (A₁₂ − A₂₂)(B₂₁ + B₂₂)

### Step 3 — (c) Combining Formulas for C [4]
• C₁₁ = M₁ + M₄ − M₅ + M₇
• C₁₂ = M₃ + M₅
• C₂₁ = M₂ + M₄
• C₂₂ = M₁ − M₂ + M₃ + M₆

### Step 4 — (d) Calculating M₁ to M₇ (A₁₁=2, A₁₂=3, A₂₁=4, A₂₂=5; B₁₁=6, B₁₂=7, B₂₁=8, B₂₂=9) [7]
• M₁ = (2 + 5)(6 + 9) = 7 × 15 = 105
• M₂ = (4 + 5) × 6 = 9 × 6 = 54
• M₃ = 2 × (7 − 9) = 2 × (−2) = -4
• M₄ = 5 × (8 − 6) = 5 × 2 = 10
• M₅ = (2 + 3) × 9 = 5 × 9 = 45
• M₆ = (4 − 2)(6 + 7) = 2 × 13 = 26
• M₇ = (3 − 5)(8 + 9) = (−2) × 17 = -34

### Step 5 — (e) Computing C and Cross-Checking [4]
• C₁₁ = 105 + 10 − 45 + (−34) = 36
• C₁₂ = −4 + 45 = 41
• C₂₁ = 54 + 10 = 64
• C₂₂ = 105 − 54 + (−4) + 26 = 73
Quick Standard Sanity Check: [2·6+3·8=36, 2·7+3·9=41; 4·6+5·8=64, 4·7+5·9=73] — 100% EXACT MATCH!

**Final Answer:** Standard = 8 mults, Strassen = 7 mults | M₁=105, M₂=54, M₃=-4, M₄=10, M₅=45, M₆=26, M₇=-34 | C = [[36, 41], [64, 73]].

> **Exam Tip:** ALWAYS verify your final C matrix using standard row×column dot products in 10 seconds — if even one entry differs, you immediately catch which M_k had a sign slip!

---

## Q74 — [DAA Special • Test 1] ★ Special: Test 1 (2026) (25 Marks)

**Prompt:**

[TEST 1 — Q4 (25 Marks): ZETDC Repair Crews (Dijkstra's Shortest Path)]
ZETDC crews measure two-way distances (km) between depots:
A–B: 4, A–C: 2, B–C: 1, B–D: 5, C–D: 8, C–E: 10, D–E: 2. The repair crew starts at A.
(a) Write the initial distance table. [3]
(b) Update the table after each depot is finalised. [10]
(c) State the final distances. [4]
(d) State the shortest route to E as a sequence. [4]
(e) Recommend how ZETDC should use the result, and justify. [4]

| Step / Finalised | A | B | C | D | E |
| --- | --- | --- | --- | --- | --- |
| Init | 0 (—) | ∞ | ∞ | ∞ | ∞ |
| 1. Lock A (0) | [0] | 4 (A) | 2 (A) | ∞ | ∞ |
| 2. Lock C (2) | [0] | 3 (C)* | [2] | 10 (C) | 12 (C) |
| 3. Lock B (3) | [0] | [3] | [2] | 8 (B)* | 12 (C) |
| 4. Lock D (8) | [0] | [3] | [2] | [8] | 10 (D)* |
| 5. Lock E (10) | [0] | [3] | [2] | [8] | [10] |

### Step 1 — (a) Initial Distance & Predecessor Table [3]
Source = A: dist[A] = 0 (prev = —); dist[B] = ∞, dist[C] = ∞, dist[D] = ∞, dist[E] = ∞; Finalised set S = ∅.

### Step 2 — (b) Step-by-Step Finalisation Trace [10]
1. Finalise A (dist = 0): Relax A–B(4) ⇒ B = 4(A); Relax A–C(2) ⇒ C = 2(A).
2. Finalise C (smallest unvisited, dist = 2): Relax C–B(1) ⇒ 2+1 = 3 < 4 ⇒ UPDATE B = 3(C)! Relax C–D(8) ⇒ D = 10(C); Relax C–E(10) ⇒ E = 12(C).
3. Finalise B (smallest unvisited, dist = 3): Relax B–D(5) ⇒ 3+5 = 8 < 10 ⇒ UPDATE D = 8(B)!
4. Finalise D (smallest unvisited, dist = 8): Relax D–E(2) ⇒ 8+2 = 10 < 12 ⇒ UPDATE E = 10(D)!
5. Finalise E (dist = 10): All neighbours finalised. Algorithm terminates.
Finalisation order: A → C → B → D → E.

### Step 3 — (c) & (d) Final Distances & Shortest Route to E [8]
• (c) Final Shortest Distances from A: A = 0 km, C = 2 km, B = 3 km, D = 8 km, E = 10 km.
• (d) Shortest Route to E (backtracking prev: E←D←B←C←A): A → C → B → D → E (2 + 1 + 5 + 2 = 10 km, saving 2 km vs A→C→E = 12 km).

### Step 4 — (e) Operational Recommendation for ZETDC [4]
• Dispatch crews along A → C → B → D → E (10 km) for faults at E to minimise outage restoration time and fuel cost — and pre-store the full shortest-path tree from Depot A to instantly dispatch crews to ANY depot (B, C, D, or E). Re-run with travel-time weights if traffic or road closures occur.

**Final Answer:** Final Distances from A: A=0, C=2, B=3, D=8, E=10 km | Shortest Route to E: A → C → B → D → E (10 km).

> **Exam Tip:** Notice the sneaky relaxation chain: C updates B (4→3), then B updates D (10→8), then D updates E (12→10)! Always track the predecessor column so backtracking is effortless.

---

## Q75 — [DAA Special • Test 2] ★ Special: Test 2 (2026) (25 Marks)

**Prompt:**

[TEST 2 — Q1 (25 Marks): Zimplats Matrix Methods]
Zimplats compares the standard divide-and-conquer matrix method with Strassen's method for risk models.
(a) State Strassen's recurrence and explain each term. [5]
(b) State the standard method's recurrence and explain how it differs. [4]
(c) Solve both recurrences using the Master Theorem. [8]
(d) Calculate the scalar multiplications for 8×8 matrices using each method. [4]
(e) Recommend a method for very large matrices, and justify. [4]

### Step 1 — (a) Strassen's Recurrence & Term Meanings [5]
• Recurrence: T(n) = 7T(n/2) + Θ(n²)  (or 7T(n/2) + c·n²), with T(1) = 1.
• Meaning of each term:
  – a = 7: 7 recursive matrix multiplications (M₁..M₇) per divide step.
  – n/2 (b = 2): Each n×n matrix is split into four (n/2)×(n/2) submatrices.
  – Θ(n²): Cost of the 18 matrix additions/subtractions to form M₁..M₇ and combine C₁₁..C₂₂.

### Step 2 — (b) Standard Divide-and-Conquer Recurrence & Key Difference [4]
• Recurrence: T(n) = 8T(n/2) + Θ(n²), with T(1) = 1.
• Difference: Standard divide-and-conquer makes 8 recursive submatrix multiplications (a = 8) vs Strassen's 7 (a = 7) — reducing the branching factor at EVERY level of recursion at the expense of extra O(n²) additions.

### Step 3 — (c) Solving Both Recurrences via the Master Theorem [8]
Recall Master Theorem for T(n) = aT(n/b) + f(n), comparing f(n) against n^(log_b a):
• Standard: a = 8, b = 2, f(n) = Θ(n²).
  – Critical term: n^(log₂ 8) = n³.
  – Since f(n) = n² = O(n^(3 − ε)) with ε = 1 > 0 → Master Theorem Case 1 applies ⇒ T(n) = Θ(n³).
• Strassen: a = 7, b = 2, f(n) = Θ(n²).
  – Critical term: n^(log₂ 7) ≈ n^2.8074.
  – Since f(n) = n² = O(n^(2.8074 − ε)) with ε ≈ 0.807 > 0 → Master Theorem Case 1 applies ⇒ T(n) = Θ(n^(log₂ 7)) ≈ Θ(n^2.807).

### Step 4 — (d) Exact Scalar Multiplications for 8×8 Matrices [4]
Since n = 8 = 2³, recursion depth is k = log₂ 8 = 3 levels:
• Standard method: 8³ = 512 scalar multiplications (also n³ = 8³ = 512).
• Strassen's method: 7³ = 343 scalar multiplications (saving 169 multiplications — 33% fewer!).

### Step 5 — (e) Recommendation for Very Large Matrices [4]
• Recommend STRASSEN'S METHOD (or Hybrid Strassen that switches to standard multiplication below a small crossover size like 32×32 or 64×64).
• Justification: Because n^2.807 grows significantly slower than n³, savings compound exponentially with depth — (7/8)^k shrinks rapidly for large n — while switching to standard at small submatrices avoids Strassen's extra addition and cache overhead.

**Final Answer:** Strassen: T(n)=7T(n/2)+Θ(n²) ⇒ Θ(n^2.807), 8×8 = 343 mults | Standard: T(n)=8T(n/2)+Θ(n²) ⇒ Θ(n³), 8×8 = 512 mults | Recommend (Hybrid) Strassen for very large matrices.

> **Exam Tip:** Always check Case 1 explicitly by naming ε > 0 (e.g., ε = 1 for standard; ε ≈ 0.807 for Strassen) — that wins full marks on the Master Theorem proof!

---

## Q76 — [DAA Special • Test 2] ★ Special: Test 2 (2026) (25 Marks)

**Prompt:**

[TEST 2 — Q2 (25 Marks): Swiss Buses Demand Forecasting (Memoization with Fibonacci)]
Swiss Buses models repeat-booking demand across Bulawayo–Johannesburg using naive recursive Fibonacci:
  Fib(n): if n <= 1: return n; return Fib(n-1) + Fib(n-2)
(a) Draw the recursion tree for Fib(5), explain why the naive algorithm has exponential time complexity, and state the exact number of function calls made for Fib(5). [6]
(b) Explain memoization and write pseudocode for a memoized Fib(n) using an array/dictionary. [7]
(c) Trace memoized Fib(6): show memo table contents after each distinct subproblem is computed for the first time, and state the total number of recursive calls made. [6]
(d) Compare time complexity of naive vs memoized Fib(n), explaining how it drops from O(2ⁿ) to O(n) and why this matters for Swiss Buses at large n. [6]

### Step 1 — (a) Recursion Tree for Fib(5) & Exact Call Count [6]
Recursion Tree for Fib(5) (returns 5):
                  Fib(5)
               /          \
           Fib(4)          Fib(3)
          /      \        /      \
       Fib(3)   Fib(2)  Fib(2)  Fib(1)
      /    \    /   \   /   \
   Fib(2) F(1) F(1) F(0) F(1) F(0)
   /   \
 F(1)  F(0)
• Exact Function Calls for Fib(5): 1 + 2 + 4 + 6 + 2 = 15 calls! (Formula: C(n) = 2·Fib(n+1) − 1 = 2(8) − 1 = 15.)
• Why Exponential O(2ⁿ): Each call branches into 2 recursive subcalls and RECOMPUTES the same overlapping subproblems repeatedly (e.g., Fib(2) computed 3×, Fib(3) computed 2×, Fib(1) computed 5×).

### Step 2 — (b) Memoization Explained & Pseudocode [7]
• Memoization (Top-Down Dynamic Programming): Stores ('caches') the result of each subproblem in a table/dictionary the first time it is computed. Whenever the same subproblem is requested again, the cached answer is returned in O(1) time instead of re-recursing.
• Pseudocode:
  memo = {}   // or array initialized to -1
  Algorithm FibMemo(n, memo):
      if n <= 1:
          memo[n] = n
          return n
      if n is in memo:
          return memo[n]            // O(1) cache hit!
      memo[n] = FibMemo(n - 1, memo) + FibMemo(n - 2, memo)
      return memo[n]

### Step 3 — (c) Memo Table Trace for Fib(6) & Total Calls [6]
Evaluating left branch first (Fib(6) → Fib(5) → Fib(4) → Fib(3) → Fib(2) → Fib(1), Fib(0)):
1. Fib(1) base → memo = {1: 1}
2. Fib(0) base → memo = {1: 1, 0: 0}
3. Fib(2) = 1+0 = 1 → memo = {0:0, 1:1, 2:1}
4. Fib(3) = Fib(2)+Fib(1)[hit] = 1+1 = 2 → memo = {0:0, 1:1, 2:1, 3:2}
5. Fib(4) = Fib(3)+Fib(2)[hit] = 2+1 = 3 → memo = {0:0, 1:1, 2:1, 3:2, 4:3}
6. Fib(5) = Fib(4)+Fib(3)[hit] = 3+2 = 5 → memo = {0:0, 1:1, 2:1, 3:2, 4:3, 5:5}
7. Fib(6) = Fib(5)+Fib(4)[hit] = 5+3 = 8 → memo = {0:0, 1:1, 2:1, 3:2, 4:3, 5:5, 6:8}
• Total Function Calls for FibMemo(6): 11 calls (2n − 1 = 2(6) − 1 = 11: one call down the spine 6..0 = 7 calls + 4 O(1) cache-hit right-branch calls for 1, 2, 3, 4; compare vs 25 calls naive!).

### Step 4 — (d) Complexity Comparison O(2ⁿ) vs O(n) & Business Impact [6]
• Naive Recursive: O(2ⁿ) time (tightly Θ(φⁿ) ≈ Θ(1.618ⁿ)), O(n) stack space.
• Memoized DP: O(n) time, O(n) space (memo table + recursion stack).
• Why it drops to O(n): There are only (n + 1) distinct subproblems (0..n). Each subproblem is computed ONCE and looked up at most twice in O(1), giving 2n − 1 = O(n) calls total.
• Why It Matters for Swiss Buses: At n = 50 departures, naive 2⁵⁰ ≈ 10¹⁵ calls freezes the ticketing server for days/years, whereas memoized Fib(50) finishes in ~99 calls (< 0.01 milliseconds), enabling instant demand forecasting!

**Final Answer:** Fib(5) naive = 15 calls (returns 5) | FibMemo(6) = 8 in 11 calls (table {0:0, 1:1, 2:1, 3:2, 4:3, 5:5, 6:8}) | Memoization slashes complexity from O(2ⁿ) to O(n).

> **Exam Tip:** Memorize both exact call formulas: Naive Fib(n) makes 2·Fib(n+1) − 1 calls (Fib(5) = 15); Memoized Fib(n) makes 2n − 1 calls for n ≥ 1 (Fib(6) = 11)!

---

## Q77 — [DAA Special • Test 2] ★ Special: Test 2 (2026) (25 Marks)

**Prompt:**

[TEST 2 — Q3 (25 Marks): Steward Bank Fraud Check]
The fraud check takes exactly f(n) = 5n + 20 steps for n transactions.
(a) State the formal definitions of Big-Omega and Big-Theta. [6]
(b) Prove f(n) = Ω(n). [5]
(c) Prove f(n) = Θ(n) by finding explicit constants c₁, c₂, and k. [6]
(d) Explain what Θ tells the bank that O alone does not. [4]
(e) Recommend which notation Steward Bank should quote to regulators, and justify. [4]

### Step 1 — (a) Formal Definitions of Big-Ω and Big-Θ [6]
• Big-Omega [3]: f(n) = Ω(g(n)) iff there exist positive constants c > 0 and k ≥ 1 such that 0 ≤ c·g(n) ≤ f(n) for all n ≥ k.
• Big-Theta [3]: f(n) = Θ(g(n)) iff there exist positive constants c₁ > 0, c₂ > 0, and k ≥ 1 such that 0 ≤ c₁·g(n) ≤ f(n) ≤ c₂·g(n) for all n ≥ k.

### Step 2 — (b) Proof that f(n) = Ω(n) [5]
We need c > 0 and k ≥ 1 such that c·n ≤ 5n + 20 for all n ≥ k.
Since 20 > 0 for all n ≥ 1:
  5n + 20 ≥ 5n   for all n ≥ 1.
Choose c = 5 and k = 1 (check n = 1: 5(1) = 5 ≤ 25 ✓). Therefore f(n) = Ω(n).

### Step 3 — (c) Proof that f(n) = Θ(n) with c₁, c₂, and k [6]
We need c₁·n ≤ 5n + 20 ≤ c₂·n for all n ≥ k:
• Lower bound: 5n ≤ 5n + 20 for all n ≥ 1 ⇒ c₁ = 5.
• Upper bound: Since 20 ≤ 20n for all n ≥ 1, 5n + 20 ≤ 5n + 20n = 25n ⇒ c₂ = 25, k = 1.
  (Alternative cleaner choice: for n ≥ 20, 20 ≤ n ⇒ 5n + 20 ≤ 6n ⇒ c₁ = 5, c₂ = 6, k = 20.)
Combining: 5n ≤ 5n + 20 ≤ 25n for all n ≥ 1 (c₁ = 5, c₂ = 25, k = 1). Therefore f(n) = Θ(n).

### Step 4 — (d) What Θ Tells Steward Bank That O Alone Does Not [4]
• Big-O is ONLY a ceiling (upper bound) — technically 5n + 20 is ALSO O(n²), O(n³), and O(2ⁿ)! An O-bound can be loosely overstated and does not guarantee a lower bound.
• Big-Θ traps f(n) from BOTH above AND below (both O(n) and Ω(n)), proving the fraud check grows strictly linearly — never faster than linear and never magically faster (like O(log n)).

### Step 5 — (e) Recommended Notation for Regulators [4]
• Quote Θ(n): Regulators want an exact, honest, unambiguous performance guarantee for SLA/compliance audits. Θ(n) communicates the true tight linear scaling without hiding behind a loose Big-O ceiling.

**Final Answer:** Ω(n): c=5, k=1 | Θ(n): c₁=5, c₂=25, k=1 (or c₁=5, c₂=6, k=20) | Quote Θ(n) to regulators because it gives an exact tight bound (both ceiling and floor), unlike loose Big-O.

> **Exam Tip:** Always verify your chosen (c₁, c₂, k) at n = k explicitly in your exam answer: at n=1, 5(1)=5 ≤ 25 ≤ 25(1)=25 ✓!

---

## Q78 — [DAA Special • Test 2] ★ Special: Test 2 (2026) (25 Marks)

**Prompt:**

[TEST 2 — Q4 (25 Marks): NRZ Wagon Weights (Insertion Sort)]
NRZ must order wagon weights. The method takes the next weight and slides it left until it sits in its correct place among the weights already ordered (Insertion Sort).
(a) Write the pseudo-code for this algorithm. [8]
(b) State the input and output of your algorithm. [3]
(c) State the best-case and worst-case complexity with working. [6]
(d) Describe the worst-case input. [4]
(e) Recommend whether NRZ should use it for 500 wagons that usually arrive nearly sorted, and justify. [4]

### Step 1 — (a) Insertion Sort Pseudo-Code [8]
Algorithm InsertionSort(weights[0..n-1], n):
  for i = 1 to n - 1:
      key = weights[i]
      j = i - 1
      while j >= 0 and weights[j] > key:
          weights[j + 1] = weights[j]
          j = j - 1
      weights[j + 1] = key
  return weights

### Step 2 — (b) Input and Output [3]
• Input: Array `weights[0..n-1]` of n numeric wagon weights (n ≥ 1).
• Output: The same n wagon weights sorted in ascending order: weights[0] ≤ weights[1] ≤ … ≤ weights[n−1].

### Step 3 — (c) Best-Case & Worst-Case Complexity with Working [6]
• Best Case (Already Sorted): For each i from 1 to n−1, weights[i−1] ≤ key on the very first check, so the while loop executes 0 shifts (1 comparison per pass).
  Total comparisons = n − 1 ⇒ Θ(n) (O(n)) linear time!
• Worst Case (Reverse Sorted): For each i from 1 to n−1, key must slide past all i preceding elements.
  Total comparisons/shifts = 1 + 2 + … + (n − 1) = n(n − 1) / 2 = ½n² − ½n ⇒ Θ(n²) (O(n²)).

### Step 4 — (d) Worst-Case Input [4]
• An array sorted in strictly DESCENDING (reverse) order (heaviest wagon first, lightest wagon last), forcing every new wagon to compare against and shift every single previously sorted wagon.

### Step 5 — (e) Recommendation for 500 Nearly-Sorted NRZ Wagons [4]
• Recommendation: YES — NRZ SHOULD use Insertion Sort here!
• Justification: (1) Insertion Sort is adaptive — on nearly-sorted wagons, each wagon slides only a tiny constant number of positions, achieving near-linear O(n) speed (~500–2,000 ops); (2) n = 500 is small, so low constant overhead and O(1) in-place memory outperform Merge Sort's recursion overhead.

**Final Answer:** Insertion Sort: Best case = Θ(n) (already sorted); Worst case = Θ(n²) (reverse sorted, n(n−1)/2 shifts). YES — recommend for 500 nearly-sorted NRZ wagons (adaptive O(n) behavior + O(1) space).

> **Exam Tip:** Contrast this directly with Test 1 Q2 (Selection Sort): Selection Sort is NON-adaptive (Θ(n²) even on nearly-sorted lists), whereas Insertion Sort IS adaptive (O(n) on nearly-sorted lists)!

---

## Q79 — [Mguni Care Pkg • Part A] ★ Special: Care Pkg A (Intro) (25 Marks)

**Prompt:**

[Mguni Q1 — Econet EcoCash PIN Entry]
A developer wrote: 1) Ask for the PIN. 2) If it is wrong, go back to step 1. 3) Otherwise, buy the airtime.
(a) State the six characteristics of an algorithm. [6]
(b) Identify which characteristic the steps violate and justify. [4]
(c) Rewrite the steps as pseudo-code allowing at most 3 PIN attempts. [6]
(d) Explain how your rewrite satisfies finiteness and definiteness. [4]
(e) Recommend whether Econet should lock the account after 3 failures, and justify. [5]

### Step 1 — (a) Six Characteristics of an Algorithm [6]
1. Input (≥0 well-defined inputs) | 2. Output (≥1 defined output) | 3. Definiteness (every step clear & unambiguous) | 4. Finiteness (terminates in finite steps) | 5. Effectiveness (each step basic/feasible) | 6. Generality/Correctness (works for all valid inputs in its domain).

### Step 2 — (b) Violated Characteristic [4]
• Violates FINITENESS: 'If it is wrong, go back to step 1' has no attempt limit or exit condition. A user who forgot their PIN (or a brute-force attacker) loops forever without terminating.

### Step 3 — (c) Bounded Pseudo-Code (Max 3 Attempts) [6]
Algorithm BuyAirtime(storedPIN, amount):
  attempts = 0
  while attempts < 3:
      pin = readPIN()
      attempts = attempts + 1
      if pin == storedPIN:
          processAirtimePurchase(amount)
          return 'SUCCESS'
      display('Incorrect PIN')
  lockAccount()
  return 'ACCOUNT_LOCKED'

### Step 4 — (d) & (e) Finiteness, Definiteness & Lockout Recommendation [9]
• (d) Finiteness: `attempts` increments by 1 each iteration and the loop strictly stops at `attempts == 3` (max 3 iterations). Definiteness: Every test (`attempts < 3`, `pin == storedPIN`) and outcome (`SUCCESS` vs `ACCOUNT_LOCKED`) is exact with zero ambiguity.
• (e) YES — Econet should temporarily lock the account after 3 failed PIN attempts (with secure identity-verified reset) to stop brute-force PIN guessing on stolen phones and protect customer EcoCash balances.

**Final Answer:** Violates FINITENESS (infinite retry loop). Fix with bounded `attempts < 3` counter; YES lock account after 3 failures to block brute-force attacks.

> **Exam Tip:** Examiner's Angle (Mr. Mguni): 'go back to step 1' with no limit is the signature of an endless loop. Name the broken characteristic first, then fix it.

---

## Q80 — [Mguni Care Pkg • Part A] ★ Special: Care Pkg A (Intro) (25 Marks)

**Prompt:**

[Mguni Q2 — CBZ Loan Rule]
CBZ's draft rule: "Approve the loan if the applicant seems reliable and has a decent income."
(a) Define an algorithm. [3]
(b) Identify the characteristic broken and quote the phrases responsible. [5]
(c) Rewrite the rule as precise steps using your own thresholds. [6]
(d) Apply your rule to two applicants and show each gets exactly one outcome. [5]
(e) Recommend whether CBZ should fully automate the decision, and justify. [6]

### Step 1 — (a) & (b) Definition & Broken Characteristic [8]
• (a) Algorithm: A finite, unambiguous, step-by-step computational procedure that transforms defined inputs into a well-defined output in finite time.
• (b) Violates DEFINITENESS (Unambiguity): The subjective phrases "seems reliable" and "has a decent income" have no numeric thresholds — two loan officers or computers could evaluate the same applicant differently.

### Step 2 — (c) Precise, Unambiguous Rewrite [6]
Input: creditScore (0–850), monthlyIncome (USD), existingDebt (USD), employmentMonths.
1. If creditScore >= 650 AND monthlyIncome >= 800 AND (existingDebt / monthlyIncome) <= 0.40 AND employmentMonths >= 12:
      output 'APPROVED'
2. Else:
      output 'DECLINED'

### Step 3 — (d) Trace on Two Applicants [5]
• Applicant 1 (Score=710, Income=$1,200, Debt=$300 → ratio 0.25, Emp=24 mo): All 4 checks TRUE ⇒ uniquely 'APPROVED'.
• Applicant 2 (Score=610, Income=$750, Debt=$350 → ratio 0.47, Emp=6 mo): Fails checks ⇒ uniquely 'DECLINED'.
Every valid input produces exactly one deterministic outcome.

### Step 4 — (e) Automation Recommendation [6]
• Recommend SEMI-AUTOMATION (human-in-the-loop for borderline/large loans), NOT blind full automation for all loans.
• Justification: Automated rules ensure speed, fairness, and consistency for clear approvals/rejections, but human credit officers are still needed for edge cases (collateral nuances, seasonal farm/informal income, regulatory accountability).

**Final Answer:** Violates DEFINITENESS via 'seems reliable' and 'decent income'. Replace with exact numeric thresholds; recommend semi-automated decisions with human review on edge cases.

> **Exam Tip:** Examiner's Angle (Mr. Mguni): Quote the exact trigger words ('seems', 'decent') before rewriting so zero judgement calls remain.

---

## Q81 — [Mguni Care Pkg • Part A] ★ Special: Care Pkg A (Intro) (25 Marks)

**Prompt:**

[Mguni Q4 — Econet Steps vs Stopwatch]
Algorithm A takes 4n² steps and Algorithm B takes 120n steps for n transfers. A developer ran A on a new server (0.2 s) and B on an old server (4 s).
(a) Define an algorithm. [3]
(b) Does the timing prove A is the better algorithm? Explain. [5]
(c) Explain what counting steps removes from the comparison. [5]
(d) Calculate the steps of A and B for n = 10 and n = 1,000. [6]
(e) Recommend which algorithm Econet should adopt for millions of transfers, and justify. [6]

### Step 1 — (a), (b) & (c) Why Stopwatch Timing Fails [13]
• (a) Algorithm: A finite, unambiguous sequence of executable steps transforming input into output.
• (b) NO — the timing proves nothing about algorithm quality because A and B ran on DIFFERENT hardware (new vs old server) and likely at a small n.
• (c) Counting primitive steps removes hardware/CPU speed, compiler/language differences, OS background load, and memory/cache variations — isolating pure mathematical growth rate as a function of n.

### Step 2 — (d) Step Count Calculations [6]
• At n = 10: A = 4(10)² = 400 steps | B = 120(10) = 1,200 steps (A looks faster at tiny n < 30!).
• At n = 1,000: A = 4(1,000)² = 4,000,000 steps | B = 120(1,000) = 120,000 steps (B is already 33.3× fewer steps!).
  (Crossover point: 4n² = 120n ⇒ n = 30.)

### Step 3 — (e) Recommendation for Millions of Transfers [6]
• Adopt ALGORITHM B (120n = O(n)). At n = 1,000,000, A requires 4 × 10¹² steps (~11 hours at 10⁸ steps/s) while B requires only 1.2 × 10⁸ steps (~1.2 seconds). Linear O(n) crushes quadratic O(n²) at scale regardless of server hardware.

**Final Answer:** Timing on unequal hardware is invalid. n=10: A=400, B=1,200 | n=1,000: A=4,000,000, B=120,000 (crossover n=30). Adopt B (O(n)) for millions of transfers.

> **Exam Tip:** Examiner's Angle: Always compute the crossover point (4n² = 120n ⇒ n = 30) to prove WHY A only wins for tiny n!

---

## Q82 — [Mguni Care Pkg • Part A] ★ Special: Care Pkg A (Intro) (25 Marks)

**Prompt:**

[Mguni Q5 — EcoCash App Resources]
The EcoCash app is cloud-based and runs on phones.
(a) List the five things we can measure about an algorithm. [5]
(b) Match each complaint to a measure: "drains my battery", "uses too much data", "takes too long to load", "needs too much memory", "needs too many CPU registers". [6]
(c) Explain what time complexity measures. [4]
(d) If each transaction sends 5 MB, calculate the network use for 1,000 transactions. [4]
(e) Recommend which measure matters most for a phone app, and justify. [6]

### Step 1 — (a) Five Measurable Algorithm Resources [5]
1. Time (execution steps / runtime)
2. Space / Memory (RAM used)
3. Network / Communication Bandwidth (data transmitted)
4. Energy / Power Consumption (battery usage)
5. Processor / Hardware Resources (CPU cycles & registers).

### Step 2 — (b) Complaint-to-Measure Matching [6]
• "drains my battery" → Energy / Power consumption
• "uses too much data" → Network / Bandwidth usage
• "takes too long to load" → Time complexity (execution time)
• "needs too much memory" → Space complexity (RAM)
• "needs too many CPU registers" → Processor / Hardware register usage

### Step 3 — (c) & (d) Time Complexity & Network Calculation [8]
• (c) Time Complexity: Measures how the number of elementary operations (steps) executed by an algorithm grows as a function of input size n — independent of CPU speed.
• (d) Network Use = 5 MB × 1,000 = 5,000 MB = 5 GB (or ~4.88 GiB).

### Step 4 — (e) Most Critical Measure for a Zimbabwean Mobile App [6]
• Recommend NETWORK / DATA USAGE and BATTERY/ENERGY (alongside Time for responsiveness) — specifically Network Bandwidth is paramount for EcoCash in Zimbabwe where mobile data bundles are costly and connections can be slow/intermittent; minimizing payload size (e.g., KB instead of 5 MB!) simultaneously improves load time AND battery life!

**Final Answer:** 5 measures: Time, Space, Network, Energy, CPU/Registers | 1,000 × 5 MB = 5,000 MB (5 GB) | Network usage (and energy) is critical on mobile phones.

> **Exam Tip:** Examiner's Angle: Convert 5,000 MB cleanly to 5 GB and link your recommendation to real mobile constraints (expensive data bundles & limited battery).

---

## Q83 — [Mguni Care Pkg • Part B] ★ Special: Care Pkg B (Complexity) (25 Marks)

**Prompt:**

[Mguni Q11 — Econet Billing Routines]
Routine A: fee = 20; tax = fee * 0.15; total = fee + tax; print(total)
Routine B: for i = 0 to n-1: total = total + bill[i]
Routine C: for i = 0 to n-1: for j = 0 to n-1: compare(bill[i], bill[j])
Routine D: for i = 0 to n-1: print(name[i]);  for j = 0 to n-1: print(number[j])
(a) State the time complexity of Routine A and explain. [4]
(b) State the time complexity of Routine B and explain. [4]
(c) State the time complexity of Routine C and explain. [5]
(d) Show the working for Routine D, including dropping the constant. [6]
(e) Rank the four routines and recommend which Econet should optimise first. [6]

### Step 1 — (a), (b), (c) Complexities of Routines A, B, and C [13]
• (a) Routine A = O(1): Executes exactly 4 fixed statements regardless of input size n.
• (b) Routine B = O(n): Single loop runs n times with O(1) work per iteration → linear growth.
• (c) Routine C = O(n²): Two nested loops each running n times → n × n = n² calls to `compare`.

### Step 2 — (d) Working for Routine D (Sequential Loops!) [6]
• Loop 1 runs n times (`print(name[i])`).
• Loop 2 runs SEPARATELY (sequentially, NOT nested!) n times (`print(number[j])`).
• Total steps: f(n) = n + n = 2n.
• Drop multiplicative constant 2 ⇒ O(n) (same asymptotic class as Routine B, NOT O(n²)!).

### Step 3 — (e) Ranking & Optimisation Priority [6]
• Ranking (fastest → slowest growth): Routine A [O(1)] < Routine B [O(n)] = Routine D [O(n)] < Routine C [O(n²)].
• Optimise ROUTINE C FIRST: At n = 1,000,000 subscribers, Routine C does 10¹² operations vs Routine D's 2 × 10⁶. Replacing nested pairwise comparison with hashing/sorting cuts it from O(n²) to O(n) or O(n log n).

**Final Answer:** A = O(1), B = O(n), C = O(n²), D = 2n = O(n) | Rank: A < B = D < C | Optimise Routine C first.

> **Exam Tip:** Examiner's Angle: Sequential loops ADD (n + n = 2n = O(n)); nested loops MULTIPLY (n × n = n² = O(n²)).

---

## Q84 — [Mguni Care Pkg • Part B] ★ Special: Care Pkg B (Complexity) (25 Marks)

**Prompt:**

[Mguni Q13 — Zimplats Algorithm Choice]
Zimplats' ore-sorting software could use algorithms with complexities n, n log₂ n, n², and 2ⁿ.
(a) Complete a table of values for n = 4, 8, and 16. [8]
(b) Rank the four from slowest to fastest growing. [3]
(c) Explain why the 2ⁿ algorithm becomes impractical for ore samples. [5]
(d) At 10⁸ steps/second, estimate the time for the n² algorithm on n = 1,000,000 samples. [5]
(e) Recommend the slowest-growing class Zimplats should accept, and justify. [4]

| n | n | n log₂ n | n² | 2ⁿ |
| --- | --- | --- | --- | --- |
| 4 | 4 | 8 | 16 | 16 |
| 8 | 8 | 24 | 64 | 256 |
| 16 | 16 | 64 | 256 | 65,536 |

### Step 1 — (a) & (b) Growth Table & Ranking [11]
• n = 4: n = 4 | n log₂ n = 4×2 = 8 | n² = 16 | 2ⁿ = 16
• n = 8: n = 8 | n log₂ n = 8×3 = 24 | n² = 64 | 2ⁿ = 256
• n = 16: n = 16 | n log₂ n = 16×4 = 64 | n² = 256 | 2ⁿ = 65,536
• Ranking (slowest → fastest growing): n < n log₂ n < n² < 2ⁿ.

### Step 2 — (c) Why 2ⁿ Is Impractical [5]
• Every single additional ore sample DOUBLES the work! By just n = 16, 2¹⁶ = 65,536 already exceeds n² (256) by 256×; by n = 50, 2⁵⁰ ≈ 1.13 × 10¹⁵ steps (~130 days at 10⁸ steps/s), and by n = 100 it outlasts the age of the universe.

### Step 3 — (d) Time Estimate for n² at n = 1,000,000 [5]
• Steps = (10⁶)² = 10¹² steps.
• Time = 10¹² / 10⁸ = 10,000 seconds ≈ 166.7 minutes ≈ 2.78 hours!

### Step 4 — (e) Recommendation [4]
• Accept at worst O(n log n) — and prefer O(n) where possible (e.g., Radix/Counting Sort or linear scan). At n = 10⁶, n log₂ n ≈ 2 × 10⁷ steps takes only 0.2 seconds vs 2.78 hours for n².

**Final Answer:** Rank: n < n log₂ n < n² < 2ⁿ | At n=16, 2¹⁶ = 65,536 | n² on 10⁶ @ 10⁸/s = 10,000 s (2.78 hrs) | Accept O(n) or O(n log n).

> **Exam Tip:** Examiner's Angle: Always convert 10,000 seconds into human units (~2.78 hours) so the impracticality jumps off the page!

---

## Q85 — [Mguni Care Pkg • Part B] ★ Special: Care Pkg B (Complexity) (25 Marks)

**Prompt:**

[Mguni Q17 — Air Zimbabwe Booking Routine]
  for i = 1 to n: validate(i)
  for i = 1 to n: for j = 1 to n: seat_check(i, j)
  for k = 1 to 100: log(k)
where n is the number of bookings.
(a) Count the steps in each section. [6]
(b) Combine them into one expression f(n). [4]
(c) Apply the three rules to obtain the final Big-O. [5]
(d) Explain why the third loop does not affect growth. [4]
(e) Recommend where Air Zimbabwe should focus optimisation, and justify. [6]

### Step 1 — (a) & (b) Step Count per Section & Combined f(n) [10]
• Section 1 (`for i = 1 to n`): n steps.
• Section 2 (`for i = 1 to n: for j = 1 to n`): n × n = n² steps.
• Section 3 (`for k = 1 to 100`): 100 steps (constant!).
• Combined expression: f(n) = n² + n + 100.

### Step 2 — (c) & (d) Three Rules & Why the Third Loop Is O(1) [9]
• (c) Keep dominant term (n²), drop lower-order terms (+n) and additive constants (+100) ⇒ O(n²).
• (d) The third loop's bound is hardcoded to 100 — independent of n. Whether Air Zimbabwe has 10 bookings or 10 million bookings, it still runs exactly 100 times (O(1) constant cost), so its relative share vanishes as n grows.

### Step 3 — (e) Where to Focus Optimisation [6]
• Optimise SECTION 2 (`seat_check` nested loop): It dominates 99.9%+ of runtime for large n. Replace pairwise O(n²) scanning with a hash table / seat map array so seat conflict checks run in O(1) per booking → O(n) total!

**Final Answer:** Section steps: n, n², 100 | f(n) = n² + n + 100 = O(n²) | Third loop is fixed O(1) | Optimise Section 2 (`seat_check`).

> **Exam Tip:** Examiner's Angle: A loop with a fixed numeric upper bound (like `1 to 100`) is ALWAYS O(1), NEVER O(n)!

---

## Q86 — [Mguni Care Pkg • Part B] ★ Special: Care Pkg B (Complexity) (25 Marks)

**Prompt:**

[Mguni Q20 — Old Mutual Policy Search]
  found = false
  for i = 0 to n-1:
      if policy[i] == target: found = true; break
(a) State the best-case and worst-case number of comparisons. [4]
(b) State which case Big-O reports and its value. [5]
(c) For n = 100, count comparisons when the policy is first, last, and absent. [6]
(d) Describe best-case and worst-case inputs and state Ω and O of each. [5]
(e) Recommend whether Old Mutual should worry at 5 million policies, and justify. [5]

### Step 1 — (a) & (b) Best vs Worst Case & Big-O [9]
• (a) Best case: 1 comparison (found at index 0 → `break` exits immediately). Worst case: n comparisons (found at index n−1, or absent after scanning every element).
• (b) Big-O conventionally reports the WORST-CASE upper bound → O(n) (guaranteeing runtime never exceeds linear time).

### Step 2 — (c) Exact Counts for n = 100 [6]
• First position (index 0): 1 comparison.
• Last position (index 99): 100 comparisons.
• Absent (not in array): 100 comparisons.

### Step 3 — (d) & (e) Bounds & 5-Million Policy Recommendation [10]
• (d) Best-case input: `target` sits at `policy[0]` → Ω(1) (and Θ(1) for best case). Worst-case input: `target` sits at `policy[n-1]` or is absent → O(n) (Θ(n) for worst case). Overall linear search has lower bound Ω(1) and upper bound O(n).
• (e) YES — Old Mutual SHOULD worry at 5,000,000 policies! Every lookup scans up to 5,000,000 records (2.5M average). Recommend indexing policies in a Hash Table (O(1) average) or sorted Binary Search / B-Tree (log₂ 5,000,000 ≈ 23 comparisons!).

**Final Answer:** Best = 1 (Ω(1)), Worst = n (O(n)) | n=100: first=1, last=100, absent=100 | At 5M policies switch to Binary Search (~23 comps) or Hash Table (O(1)).

> **Exam Tip:** Examiner's Angle: The `break` statement is what creates a separate O(1) best case vs O(n) worst case — without `break`, even the best case would be n comparisons!

---

## Q87 — [Mguni Care Pkg • Part C] ★ Special: Care Pkg C (Sorting) (25 Marks)

**Prompt:**

[Mguni Q23 — Hwange Colliery Output Readings (Bubble Sort — No Early Exit)]
Reference Code 3 (Bubble Sort): for i = 0 to n-2: for j = 0 to n-2-i: if a[j] > a[j+1]: swap(a[j], a[j+1]).
(a) Count the comparisons the code makes on n readings. [6]
(b) State the time complexity and justify using the three rules. [5]
(c) State the maximum number of swaps on n readings and when it happens. [5]
(d) For n = 10,000, estimate comparisons and time at 10⁸ steps/second. [5]
(e) Recommend whether Hwange should use Bubble Sort for 50,000 readings, and justify. [4]

### Step 1 — (a) & (b) Exact Comparisons & Complexity [11]
• Pass i = 0: n − 1 comparisons | Pass i = 1: n − 2 | … | Pass i = n − 2: 1 comparison.
• Total comparisons = (n − 1) + (n − 2) + … + 1 = n(n − 1) / 2 = ½n² − ½n.
• Three rules: keep dominant term ½n², drop lower-order −½n and constant ½ ⇒ O(n²) (Θ(n²) in ALL cases since this version has NO early-exit `swapped` flag!).

### Step 2 — (c) Maximum Swaps [5]
• Maximum swaps = n(n − 1) / 2 = O(n²), occurring when readings are in strictly REVERSE (descending) order (every single comparison triggers a swap!).

### Step 3 — (d) & (e) Scaling at n = 10,000 & n = 50,000 [9]
• (d) For n = 10,000: comparisons = 10,000 × 9,999 / 2 = 49,995,000 ≈ 5 × 10⁷.
  Time @ 10⁸ steps/s ≈ 5 × 10⁷ / 10⁸ = 0.50 seconds (up to ~1.0 s if worst-case swaps are counted too).
• (e) DO NOT use Bubble Sort for 50,000 readings: scaling n by 5× multiplies work by 5² = 25× (~1,249,975,000 ≈ 1.25 × 10⁹ comparisons → ~12.5–25 seconds!). Use Merge Sort or Quicksort O(n log n) (~7.8 × 10⁵ steps ≈ 0.008 seconds).

**Final Answer:** Comparisons = n(n−1)/2 = Θ(n²) | Max swaps = n(n−1)/2 (reverse sorted) | n=10,000: ~5×10⁷ comps (~0.5 s) | Avoid for 50,000 (25× slower → ~12.5 s); use O(n log n).

> **Exam Tip:** Examiner's Angle: Check Reference Code 3 carefully — it has NO early-exit flag, so comparisons are ALWAYS n(n−1)/2 even on sorted input, while swaps drop to 0 on sorted input!

---

## Q88 — [Mguni Care Pkg • Part C] ★ Special: Care Pkg C (Sorting) (25 Marks)

**Prompt:**

[Mguni Q25 — Zimpost Parcel Sorting (3-Way Elementary Sort Comparison)]
Three developers submit Selection Sort (Code 1), Insertion Sort (Code 2), and Bubble Sort (Code 3 — no early exit).
(a) State the worst-case complexity of each. [6]
(b) State which have a best case better than their worst case, and why. [6]
(c) Estimate worst-case comparisons for n = 1,000. [4]
(d) By what factor does work grow when n doubles to 2,000? Justify. [4]
(e) Recommend which to avoid for large volumes, and justify. [5]

### Step 1 — (a) Worst-Case Complexity [6]
• Selection Sort: O(n²) | Insertion Sort: O(n²) | Bubble Sort: O(n²). All three share the same quadratic worst case (~n²/2 comparisons).

### Step 2 — (b) Best-Case Comparison (CHECK THE REFERENCE CODE!) [6]
• ONLY INSERTION SORT (Reference Code 2) has a better best case: O(n), because its `while j >= 0 and a[j] > key` loop exits immediately on already-sorted input (n − 1 comparisons, 0 shifts).
• Selection Sort (Code 1) is ALWAYS O(n²) — fixed inner `for` loop has no early exit.
• Bubble Sort (Code 3, WITHOUT a `swapped` flag) is ALSO O(n²) in best case! (Note: optimized Bubble Sort with a `swapped` flag achieves O(n) best case, so mention Reference Code 3 explicitly.)

### Step 3 — (c) & (d) Numbers for n = 1,000 and Doubling to 2,000 [8]
• (c) At n = 1,000: n(n − 1) / 2 = 1,000 × 999 / 2 = 499,500 ≈ 500,000 comparisons.
• (d) Factor when n doubles (1,000 → 2,000): Factor of 4×! Because (2n)² / n² = 4 (exact: 1,999,000 / 499,500 = 4.002 ≈ 4).

### Step 4 — (e) Recommendation for Large Parcel Volumes [5]
• Avoid ALL THREE O(n²) sorts for large Zimpost volumes — especially naive Bubble Sort (worst swaps AND non-adaptive in Code 3). For large n, switch to an O(n log n) algorithm like Merge Sort or Timsort/Quicksort.

**Final Answer:** Worst case: all three O(n²) | Best case better: Insertion Sort O(n) (Bubble Code 3 has no early exit → O(n²)) | n=1,000: ~499,500 comps | Doubling n multiplies work by 4× | Avoid all O(n²) sorts at scale.

> **Exam Tip:** Examiner's Angle (Mr. Mguni): 'Check the code, not your memory of the names' — Reference Code 3 omits the early-exit flag, making Insertion Sort the ONLY O(n) best-case sort among the three!

---

## Q89 — [Mguni Care Pkg • Part C] ★ Special: Care Pkg C (Sorting) (25 Marks)

**Prompt:**

[Mguni Q27 — Zimpost Large Records (Expensive Data Movement)]
Moving a large Zimpost parcel record in memory/disk is very expensive. Zimpost compares Selection Sort and Insertion Sort.
(a) State the maximum swaps Selection Sort performs on n records. [5]
(b) State the worst-case shifts Insertion Sort performs on n records. [5]
(c) Explain which algorithm is cheaper when moving records is expensive. [5]
(d) State the time complexity of each. [5]
(e) Recommend an algorithm for Zimpost, and justify. [5]

### Step 1 — (a) & (b) Data Movement Counts [10]
• (a) Selection Sort max swaps: at most (n − 1) swaps = O(n) (only ONE swap per outer pass after finding the minimum index).
• (b) Insertion Sort worst-case shifts: 1 + 2 + … + (n − 1) = n(n − 1) / 2 = O(n²) shifts (occurs on reverse-sorted records).

### Step 2 — (c) & (d) Cost Comparison & Time Complexity [10]
• (c) Selection Sort is MUCH cheaper when record moves are expensive because it performs O(n) moves instead of O(n²) shifts — e.g., for n = 1,000 records, ≤ 999 swaps vs ~499,500 shifts (~500× fewer writes!).
• (d) Time Complexity: Selection Sort = Θ(n²) best & worst; Insertion Sort = O(n) best, Θ(n²) worst.

### Step 3 — (e) Practical Recommendation for Zimpost [5]
• Between the two, choose SELECTION SORT to minimize physical writes (≤ n − 1 swaps). Even better in production: sort lightweight pointers/indices (key + record ID) with O(n log n) Merge Sort so giant parcel records are only moved once at the end!

**Final Answer:** Selection Sort: ≤ n−1 swaps O(n) | Insertion Sort: up to n(n−1)/2 shifts O(n²) | Choose Selection Sort when record writes are expensive (or pointer-sorting + Merge Sort for large n).

> **Exam Tip:** Examiner's Angle: 'Moving is expensive' flips the usual advantage from comparisons to writes — Selection Sort wins on minimum writes!

---

## Q90 — [Mguni Care Pkg • Part C] ★ Special: Care Pkg C (Sorting) (25 Marks)

**Prompt:**

[Mguni Q30 — RBZ Reconciliation Code (Loop Bound Analysis)]
  F1: for i = 0 to n-1: for j = 0 to n-1: compare(i, j)
  F2: for i = 0 to n-1: for j = i+1 to n-1: compare(i, j)
  F3: for i = 0 to n-1: for k = 0 to 9: check(i, k)
(a) Count the steps of F1 and state its Big-O. [5]
(b) Count the steps of F2 with working and state its Big-O. [7]
(c) State the Big-O of F3 and explain. [4]
(d) Rank F1, F2, and F3 for large n. [4]
(e) Recommend which fragment RBZ should rewrite first, and justify. [5]

### Step 1 — (a) Fragment F1 [5]
• Outer loop: n iterations; Inner loop: n iterations per outer step.
• Exact steps = n × n = n² ⇒ O(n²).

### Step 2 — (b) Fragment F2 (Triangular Inner Loop) [7]
• Inner loop starts at j = i + 1, so iterations decrease each pass:
  i = 0 → (n − 1) steps | i = 1 → (n − 2) | … | i = n − 2 → 1 | i = n − 1 → 0.
• Exact steps = (n − 1) + (n − 2) + … + 1 + 0 = n(n − 1) / 2 = ½n² − ½n.
• Applying the 3 rules ⇒ O(n²) (half the exact steps of F1, but SAME quadratic asymptotic class!).

### Step 3 — (c) Fragment F3 (Fixed Inner Loop!) [4]
• Inner loop `k = 0 to 9` ALWAYS runs exactly 10 times regardless of n.
• Exact steps = 10n ⇒ drop constant 10 ⇒ O(n) linear time!

### Step 4 — (d) & (e) Ranking & Rewrite Priority [9]
• (d) Ranking (fastest → slowest for large n): F3 [10n = O(n)] ≪ F2 [½n² = O(n²)] < F1 [n² = O(n²)] (F1 and F2 share O(n²), with F1 doing ~2× the work of F2).
• (e) Rewrite F1 FIRST (highest constant AND O(n²) growth — also checks redundant (i,j) and (j,i) pairs!), followed by F2; F3 is already O(n) linear and scales cleanly.

**Final Answer:** F1 = n² → O(n²) | F2 = n(n−1)/2 → O(n²) | F3 = 10n → O(n) | Rank: F3 ≪ F2 < F1 | Rewrite F1 first (then F2).

> **Exam Tip:** Examiner's Angle: Always compute F2's exact count n(n−1)/2 before dropping the ½ — don't falsely claim F2 does n² steps!

---

## Q91 — [Mguni Care Pkg • Part D] ★ Special: Care Pkg D (D&C) (25 Marks)

**Prompt:**

[Mguni Q31 — ZETDC Meter Synchronisation (Substitution Method)]
When the n-th smart meter comes online, ZETDC's server synchronises it with all (n−1) meters already online.
Recurrence: T(n) = T(n − 1) + (n − 1), with T(1) = 0.
(a) Explain what T(n), T(n−1), and (n−1) represent for the meters. [4]
(b) Expand by substitution for the first four steps. [6]
(c) Generalise after k steps and solve to show O(n²). [7]
(d) Calculate synchronisations for 5 meters and for 10 meters. [4]
(e) Recommend whether ZETDC can use this for 10,000 meters, using numbers. [4]

### Step 1 — (a) Meaning of Each Term [4]
• T(n): Total pairwise synchronisations required to bring all n meters online.
• T(n − 1): Total synchronisations already completed for the first (n − 1) meters.
• (n − 1): New synchronisations needed to link the n-th meter with every existing meter.

### Step 2 — (b) Four Substitution Expansions [6]
1. T(n) = T(n − 1) + (n − 1)
2.      = T(n − 2) + (n − 2) + (n − 1)
3.      = T(n − 3) + (n − 3) + (n − 2) + (n − 1)
4.      = T(n − 4) + (n − 4) + (n − 3) + (n − 2) + (n − 1)

### Step 3 — (c) Generalisation After k Steps & Closed Form [7]
• After k steps: T(n) = T(n − k) + Σ_{j=1}^{k} (n − j).
• Hit base case T(1) = 0 by setting n − k = 1 ⇒ k = n − 1:
  T(n) = T(1) + 1 + 2 + … + (n − 1) = 0 + n(n − 1) / 2 = ½n² − ½n.
• Dropping lower-order term and constant ½ ⇒ T(n) = O(n²) (Θ(n²)).

### Step 4 — (d) & (e) Calculations & 10,000-Meter Verdict [8]
• (d) n = 5: 5(4)/2 = 10 synchronisations | n = 10: 10(9)/2 = 45 synchronisations.
• (e) n = 10,000: 10,000 × 9,999 / 2 = 49,995,000 (~50 million) synchronisations! DO NOT use pairwise all-to-all sync — use a central broker/hub-and-spoke or hierarchical tree (O(n) or O(n log n) syncs).

**Final Answer:** T(n) = n(n−1)/2 = O(n²) | n=5 → 10 | n=10 → 45 | n=10,000 → 49,995,000 (impractical — switch to hub/tree sync).

> **Exam Tip:** Examiner's Angle: Master Theorem CANNOT solve T(n) = T(n−1) + f(n) because input shrinks by subtraction (−1), not division (/b). Always use Substitution/Expansion!

---

## Q92 — [Mguni Care Pkg • Part D] ★ Special: Care Pkg D (D&C) (25 Marks)

**Prompt:**

[Mguni Q33 — Old Mutual Merge Sort & the Master Theorem]
Old Mutual sorts n policy records with MergeSort (2 recursive calls on halves + linear O(n) Merge).
(a) State the Master Theorem for T(n) = aT(n/b) + f(n), including all three cases. [6]
(b) From the code, identify a, b, and f(n), and compute n^(log_b a). [5]
(c) Decide which case applies and solve. [5]
(d) Explain why the Master Theorem cannot solve T(n) = T(n−1) + n, and name the method to use. [5]
(e) Recommend Merge Sort or Insertion Sort for 1,024 policies, comparing n log₂ n with n². [4]

### Step 1 — (a) Master Theorem (All Three Cases) [6]
For T(n) = aT(n/b) + f(n) where a ≥ 1, b > 1, let c_crit = log_b a:
• Case 1 (Leaves Dominate): If f(n) = O(n^(log_b a − ε)) for some ε > 0 ⇒ T(n) = Θ(n^(log_b a)).
• Case 2 (Balanced Levels): If f(n) = Θ(n^(log_b a) · log^k n) (standard k = 0: f(n) = Θ(n^(log_b a))) ⇒ T(n) = Θ(n^(log_b a) · log^(k+1) n) (standard: Θ(n^(log_b a) log n)).
• Case 3 (Root Dominates): If f(n) = Ω(n^(log_b a + ε)) for some ε > 0 AND regularity holds (a·f(n/b) ≤ c·f(n) for some c < 1, large n) ⇒ T(n) = Θ(f(n)).

### Step 2 — (b) & (c) Merge Sort Parameters & Solution [10]
• From MergeSort: 2 recursive calls (a = 2), input halved each time (b = 2), linear merge pass (f(n) = Θ(n)) → T(n) = 2T(n/2) + Θ(n).
• Critical term: n^(log₂ 2) = n¹ = n.
• Compare: f(n) = Θ(n) = Θ(n^(log₂ 2)) ⇒ MASTER THEOREM CASE 2 applies!
• Solution: T(n) = Θ(n log n).

### Step 3 — (d) Why Master Theorem Fails on T(n) = T(n−1) + n [5]
• Master Theorem ONLY applies to divide-by-b recurrences T(n) = aT(n/b) + f(n) where b > 1 (subproblem size shrinks by a constant factor). T(n) = T(n−1) + n shrinks by subtraction (−1), NOT division.
• Method to use: Iterative Substitution / Expansion (or Recursion Tree), giving T(n) = Θ(n²).

### Step 4 — (e) 1,024 Policies Comparison [4]
• Merge Sort: n log₂ n = 1,024 × 10 = 10,240 steps.
• Insertion Sort (worst case): n² = 1,024² = 1,048,576 steps (~102× more work!).
• Recommend MERGE SORT for general/unsorted policies (guaranteed Θ(n log n)).

**Final Answer:** Merge Sort: a=2, b=2, f(n)=n, n^(log₂2)=n → Case 2 ⇒ Θ(n log n) | T(n−1)+n needs Substitution | At n=1,024: 10,240 vs 1,048,576 → choose Merge Sort.

> **Exam Tip:** Examiner's Angle: Memorize ALL THREE cases of the Master Theorem verbatim (including ε > 0 and regularity condition in Case 3) — no formulas are handed out in the exam!

---

## Q93 — [Mguni Care Pkg • Part D] ★ Special: Care Pkg D (D&C) (25 Marks)

**Prompt:**

[Mguni Q34 — CBZ Cheque Routines (All 3 Master Theorem Cases)]
CBZ has three cheque-processing routines (T(1) = 1):
• T₁(n) = 4T(n/2) + n   |   • T₂(n) = 2T(n/2) + n   |   • T₃(n) = T(n/2) + n
(a) For each, state a, b, and f(n). [6]
(b) For each, compute n^(log_b a). [4]
(c) Solve T₁(n) using the Master Theorem and name the case. [5]
(d) Solve T₂(n) and T₃(n) using the Master Theorem. [6]
(e) Recommend which routine CBZ should adopt for 1,000,000 cheques, and justify. [4]

| Routine | a, b, f(n) | n^(log_b a) | Master Case | Closed Form |
| --- | --- | --- | --- | --- |
| T₁(n) = 4T(n/2) + n | a=4, b=2, n | n² | Case 1 (ε=1) | Θ(n²) |
| T₂(n) = 2T(n/2) + n | a=2, b=2, n | n | Case 2 (k=0) | Θ(n log n) |
| T₃(n) = T(n/2) + n | a=1, b=2, n | 1 | Case 3 (ε=1, c=½) | Θ(n) |

### Step 1 — (a) & (b) Parameters & Critical Terms [10]
• T₁: a = 4, b = 2, f(n) = n  ⇒  n^(log₂ 4) = n²
• T₂: a = 2, b = 2, f(n) = n  ⇒  n^(log₂ 2) = n¹ = n
• T₃: a = 1, b = 2, f(n) = n  ⇒  n^(log₂ 1) = n⁰ = 1

### Step 2 — (c) Solving T₁(n) — Case 1 [5]
• Compare f(n) = n with n^(log₂ 4) = n².
• Since n = O(n^(2 − ε)) with ε = 1 > 0, leaves dominate ⇒ CASE 1 applies.
• Solution: T₁(n) = Θ(n²).

### Step 3 — (d) Solving T₂(n) [Case 2] & T₃(n) [Case 3] [6]
• T₂(n): Compare f(n) = n with n^(log₂ 2) = n → equal (Θ(n)) ⇒ CASE 2 applies ⇒ T₂(n) = Θ(n log n).
• T₃(n): Compare f(n) = n with n^(log₂ 1) = 1 → n = Ω(n^(0 + ε)) with ε = 1 > 0.
  Regularity check: a·f(n/b) = 1·(n/2) = ½n ≤ c·n for c = ½ < 1 ✓ ⇒ CASE 3 applies ⇒ T₃(n) = Θ(n).

### Step 4 — (e) Recommendation for 1,000,000 Cheques [4]
• Adopt ROUTINE T₃ (Θ(n)): At n = 1,000,000, T₃ takes ~10⁶ steps vs T₂'s ~2 × 10⁷ steps (20× slower) and T₁'s ~10¹² steps (1,000,000× slower!).

**Final Answer:** T₁ = Θ(n²) [Case 1] | T₂ = Θ(n log n) [Case 2] | T₃ = Θ(n) [Case 3] | Adopt T₃ for 1,000,000 cheques.

> **Exam Tip:** Examiner's Angle: Always include the regularity check a·f(n/b) ≤ c·f(n) (here ½n ≤ ½n) when applying Case 3!

---

## Q94 — [Mguni Care Pkg • Part D] ★ Special: Care Pkg D (D&C) (25 Marks)

**Prompt:**

[Mguni Q39 — Econet 1,024 × 1,024 Matrices (Strassen Scaling)]
Econet multiplies two 1,024 × 1,024 risk matrices.
(a) Express the standard method's scalar multiplications as a power of 2. [5]
(b) Express Strassen's scalar multiplications as a power of 7. [6]
(c) Calculate approximately what fraction of the standard count Strassen's uses. [5]
(d) State one practical limitation of Strassen's method. [4]
(e) Recommend a method for Econet, and justify. [5]

### Step 1 — (a) & (b) Powers of 2 and 7 [11]
Note that n = 1,024 = 2¹⁰ ⇒ recursion depth k = log₂ 1,024 = 10 levels.
• (a) Standard method: n³ = (2¹⁰)³ = 2³⁰ (= 8¹⁰ = 1,073,741,824 ≈ 1.074 × 10⁹ multiplications).
• (b) Strassen's method: 7^(log₂ n) = 7¹⁰ (= 282,475,249 ≈ 2.825 × 10⁸ multiplications).

### Step 2 — (c) Fraction / Ratio Compared to Standard [5]
• Ratio = 7¹⁰ / 8¹⁰ = (7/8)¹⁰ = (0.875)¹⁰ ≈ 0.2631 ≈ 26.3% (just over 1/4 of standard multiplications — a ~73.7% reduction, or ~3.8× fewer multiplications!).

### Step 3 — (d) Practical Limitations of Strassen's Method [4]
Any one (or more) of:
1. Extra Memory & Addition Overhead: Requires 18 matrix additions/subtractions and temporary submatrix allocations per level, hurting cache locality on small submatrices.
2. Numerical Instability: Extra subtractions slightly increase floating-point rounding error vs standard multiplication.
3. Power-of-2 Requirement: Non-power-of-2 matrices require zero-padding.

### Step 4 — (e) Recommendation for Econet [5]
• Recommend HYBRID STRASSEN: Apply Strassen recursion for the upper levels (cutting ~74% of multiplications on 1,024×1,024) and switch to standard cache-friendly multiplication once submatrices reach a crossover threshold (e.g., 32×32 or 64×64).

**Final Answer:** Standard = 2³⁰ (1.074×10⁹) | Strassen = 7¹⁰ (2.825×10⁸) | Ratio = (7/8)¹⁰ ≈ 26.3% (~73.7% savings) | Recommend Hybrid Strassen.

> **Exam Tip:** Examiner's Angle: 1,024 = 2¹⁰ immediately gives depth 10 → (7/8)¹⁰ is much faster and cleaner to punch on a calculator than dividing 10-digit numbers!

---

## Q95 — [Mguni Care Pkg • Part E] ★ Special: Care Pkg E (Greedy) (25 Marks)

**Prompt:**

[Mguni Q42 — Zimplats Ore Truck (Fractional Knapsack)]
A Zimplats truck carries up to 50 kg. Ore can be loaded in fractions:
Ore A: 10 kg, value 60 | Ore B: 20 kg, value 100 | Ore C: 30 kg, value 120.
(a) State the greedy rule for loading. [4]
(b) Calculate the value-to-weight ratio of each ore and order them. [5]
(c) Fill the truck and state the fractions taken. [8]
(d) State the total value. [4]
(e) State the time complexity of the method. [4]

### Step 1 — (a) & (b) Greedy Rule & Value/Weight Ratios [9]
• (a) Greedy Rule: Always load the item with the HIGHEST value-to-weight ratio (v_i / w_i) first, taking a fraction of the last item to fill remaining capacity completely.
• (b) Ratios (sorted descending):
  1. Ore A: 60 / 10 = 6.0 per kg
  2. Ore B: 100 / 20 = 5.0 per kg
  3. Ore C: 120 / 30 = 4.0 per kg
  Order: A → B → C.

### Step 2 — (c) & (d) Loading Trace & Total Value [12]
Capacity = 50 kg:
1. Take ALL of Ore A (fraction = 1.0): 10 kg loaded, value +60, remaining = 40 kg.
2. Take ALL of Ore B (fraction = 1.0): 20 kg loaded, value +100, remaining = 20 kg.
3. Take 20/30 = 2/3 of Ore C (fraction = 2/3 ≈ 0.667): 20 kg loaded, value + (2/3)×120 = +80, remaining = 0 kg.
• Total Value = 60 + 100 + 80 = 240.

### Step 3 — (e) Time Complexity [4]
• Sorting n items by ratio takes O(n log n); single linear pass to load takes O(n) ⇒ Overall Time Complexity = O(n log n).

**Final Answer:** Order: A (6), B (5), C (4) | Fractions: A=1, B=1, C=2/3 | Total Value = 240 | Complexity = O(n log n).

> **Exam Tip:** Examiner's Angle: 'Can be loaded in fractions' = Fractional Knapsack (Greedy by v/w is provably optimal!). Never sort by raw value or raw weight alone.

---

## Q96 — [Mguni Care Pkg • Part E] ★ Special: Care Pkg E (Greedy) (25 Marks)

**Prompt:**

[Mguni Q44 — Bulawayo City Hall Bookings (Activity Selection)]
The City Hall takes one event at a time. Events (start, finish):
A(1,3), B(2,5), C(4,7), D(1,8), E(5,9), F(8,10), G(9,11), H(11,14).
(a) State the greedy rule that maximises the number of events. [4]
(b) Sort the events by finish time. [4]
(c) Select the maximum set of compatible events with trace. [8]
(d) State the time complexity of the method. [4]
(e) Recommend whether this rule suits a hall whose events pay different fees, and justify. [5]

### Step 1 — (a) & (b) Greedy Rule & Sorted Order [8]
• (a) Earliest Finish Time (EFT) Rule: Sort events by ascending finish time, always select the next compatible event (start ≥ finish of last selected) that finishes EARLIEST — leaving maximum remaining hall time.
• (b) Sorted by finish time (already ascending): A(1,3), B(2,5), C(4,7), D(1,8), E(5,9), F(8,10), G(9,11), H(11,14).

### Step 2 — (c) Selection Trace [8]
1. Select A(1,3) → last finish = 3.
2. B(2,5): 2 < 3 (clash — skip).
3. Select C(4,7): 4 ≥ 3 ✓ → last finish = 7.
4. D(1,8): 1 < 7 (skip) | E(5,9): 5 < 7 (skip).
5. Select F(8,10): 8 ≥ 7 ✓ → last finish = 10.
6. G(9,11): 9 < 10 (skip).
7. Select H(11,14): 11 ≥ 10 ✓ → last finish = 14.
• Maximum Set: {A, C, F, H} — 4 events!

### Step 3 — (d) & (e) Complexity & Weighted-Fee Limit [9]
• (d) Time Complexity: O(n log n) to sort by finish time + O(n) scan = O(n log n) (or O(n) if pre-sorted).
• (e) NO — EFT does NOT suit events with different fees! Example: two short $10 events might block one overlapping $500 conference. Weighted Interval Scheduling requires Dynamic Programming (O(n log n)) to maximize total revenue!

**Final Answer:** Rule: Earliest Finish Time | Selected: {A(1,3), C(4,7), F(8,10), H(11,14)} (4 events) | O(n log n) | Fails for weighted fees (requires DP).

> **Exam Tip:** Examiner's Angle: Always show the start ≥ last_finish check for EVERY skipped event (B, D, E, G) so the examiner sees your exact trace!

---

## Q97 — [Mguni Care Pkg • Part E] ★ Special: Care Pkg E (Greedy) (25 Marks)

**Prompt:**

[Mguni Q46 — Delta Job Sequencing with Deadlines]
Each Delta job takes 1 slot and has (deadline, profit):
J1(2, 100), J2(1, 19), J3(2, 27), J4(1, 25), J5(3, 15).
(a) State the greedy rule. [4]
(b) Sort the jobs. [4]
(c) Schedule the jobs, showing working for each. [9]
(d) State the total profit and the rejected jobs. [4]
(e) State the time complexity. [4]

### Step 1 — (a) & (b) Greedy Rule & Profit-Sorted Order [8]
• (a) Greedy Rule: Sort jobs in DESCENDING order of profit; place each job into the LATEST available time slot on or before its deadline (keeping earlier slots free for tighter deadlines). Reject if no slot ≤ deadline is free.
• (b) Sorted by profit descending: J1(d=2, p=100), J3(d=2, p=27), J4(d=1, p=25), J2(d=1, p=19), J5(d=3, p=15). Max deadline = 3 ⇒ 3 slots [Slot 1, Slot 2, Slot 3].

### Step 2 — (c) Slot Assignment Trace [9]
1. J1 (d=2, p=100): Latest free slot ≤ 2 is Slot 2 → Assign J1 to Slot 2.
2. J3 (d=2, p=27): Slot 2 taken; next latest ≤ 2 is Slot 1 → Assign J3 to Slot 1.
3. J4 (d=1, p=25): Slot 1 already taken (no free slot ≤ 1) → REJECT J4.
4. J2 (d=1, p=19): Slot 1 already taken → REJECT J2.
5. J5 (d=3, p=15): Latest free slot ≤ 3 is Slot 3 → Assign J5 to Slot 3.

### Step 3 — (d) & (e) Total Profit, Rejected Jobs & Complexity [8]
• (d) Schedule: Slot 1 = J3 (27), Slot 2 = J1 (100), Slot 3 = J5 (15) → Total Profit = 27 + 100 + 15 = 142 | Rejected: J4 and J2.
• (e) Time Complexity: O(n log n) sort + O(n·d_max) ≤ O(n²) slot search = O(n²) standard (can be optimized to O(n log n) using Disjoint Set Union / Union-Find).

**Final Answer:** Schedule: [Slot 1: J3, Slot 2: J1, Slot 3: J5] | Total Profit = 142 | Rejected: J4, J2 | Complexity: O(n²) (O(n log n) with DSU).

> **Exam Tip:** Examiner's Angle: Putting J1 in Slot 2 (NOT Slot 1!) is what saves Slot 1 for J3 (profit 27 > J4's 25) — ALWAYS pick the LATEST free slot ≤ deadline!

---

## Q98 — [Mguni Care Pkg • Part E] ★ Special: Care Pkg E (Greedy) (25 Marks)

**Prompt:**

[Mguni Q47 — Steward Bank Cash Dispenser (When Greedy Coin Change Fails)]
An ATM dispenses the fewest coins by always taking the largest coin that fits.
(a) State the greedy rule. [3]
(b) With coins {25, 10, 5, 1}, dispense 63 and state the coins used. [6]
(c) With coins {25, 10, 1}, dispense 30 using the greedy rule. [5]
(d) Show a better solution for part (c) and explain WHY greedy fails. [6]
(e) Recommend how the bank should choose coin denominations, and justify. [5]

### Step 1 — (a) & (b) Greedy Rule & Standard Coins for 63 [9]
• (a) Greedy Rule: Repeatedly pick the LARGEST coin denomination ≤ remaining amount until remaining amount = 0.
• (b) Dispensing 63 with {25, 10, 5, 1}:
  – Take 25 (rem 38) → Take 25 (rem 13) → Take 10 (rem 3) → Take 1, 1, 1 (rem 0).
  – Coins used: {25, 25, 10, 1, 1, 1} = 6 coins (provably optimal!).

### Step 2 — (c) & (d) Counterexample on {25, 10, 1} for 30 & Why Greedy Fails [11]
• (c) Greedy on 30 with {25, 10, 1}: Takes 25 (rem 5), then 1+1+1+1+1 = {25, 1, 1, 1, 1, 1} = 6 coins.
• (d) Better Optimal Solution: {10, 10, 10} = ONLY 3 coins (half as many!).
• Why Greedy Fails: The coin system {25, 10, 1} violates the GREEDY-CHOICE PROPERTY — grabbing the locally largest coin (25) leaves a remainder (5) that cannot use 10 and forces five 1-cent coins. Because greedy never backtracks, it misses the globally optimal 3×10 combination.

### Step 3 — (e) Denomination Design Recommendation [5]
• Choose a CANONICAL coin system (like {100, 50, 20, 10, 5, 1} or {25, 10, 5, 1}) where every larger denomination cleanly absorbs combinations of smaller ones so greedy is guaranteed optimal — OR if arbitrary note/coin stockouts happen in an ATM, use Dynamic Programming O(n·Amount) to guarantee fewest notes!

**Final Answer:** 63 with {25,10,5,1} = 6 coins (25+25+10+1+1+1) | 30 with {25,10,1}: Greedy = 6 coins (25+5×1) vs Optimal = 3 coins (3×10) — Greedy-Choice Property fails!

> **Exam Tip:** Examiner's Angle: Always name the violated property explicitly ('Greedy-Choice Property') alongside the numerical counterexample (6 coins vs 3 coins).

---

## Q99 — [Mguni Care Pkg • Part E] ★ Special: Care Pkg E (Greedy) (25 Marks)

**Prompt:**

[Mguni Q49 — Delta Whole-Item Loading (0/1 Knapsack Failure Counterexample)]
A 10 kg Delta truck must take WHOLE items only:
Item X: 6 kg, value 30 | Item Y: 5 kg, value 24 | Item Z: 5 kg, value 24.
(a) Calculate total value if items are chosen greedily by ratio. [5]
(b) Calculate the best possible total value. [5]
(c) Explain why greedy fails here. [5]
(d) Explain why greedy works when items CAN be split. [5]
(e) Recommend an approach for whole-item loading, and justify. [5]

### Step 1 — (a) & (b) Greedy vs Optimal Value [10]
Ratios: X = 30/6 = 5.0/kg | Y = 24/5 = 4.8/kg | Z = 24/5 = 4.8/kg.
• (a) Greedy by ratio: Picks X first (6 kg, value 30) → remaining capacity = 4 kg. Neither Y (5 kg) nor Z (5 kg) fits whole! Total Greedy Value = 30 (with 4 kg wasted).
• (b) Optimal Whole-Item Selection: Pick Y + Z (5 + 5 = 10 kg exact!) → Total Optimal Value = 24 + 24 = 48 (+60% higher than greedy!).

### Step 2 — (c) & (d) Why Greedy Fails on 0/1 vs Succeeds on Fractional [10]
• (c) Why Greedy Fails on 0/1: Indivisibility breaks the Greedy-Choice Property — committing to X leaves 4 kg of unusable dead space, whereas skipping X allows Y+Z to pack 100% of capacity for higher total value.
• (d) Why Greedy Works When Splittable: If items split freely, no capacity is ever wasted — after taking X (6 kg, val 30), the remaining 4 kg takes 4/5 of Y (+19.2) for 49.2 total, strictly beating Y+Z (48) because every single kg carries the highest possible value density.

### Step 3 — (e) Recommended Approach for Whole-Item Loading [5]
• Use 0/1 KNAPSACK DYNAMIC PROGRAMMING (`dp[i][w] = max(dp[i-1][w], v_i + dp[i-1][w - w_i])`, time O(nW)), which systematically evaluates include vs exclude subproblems and guarantees the global optimum.

**Final Answer:** Greedy picks X alone = 30 (4 kg wasted) | Optimal picks Y + Z = 48 | Indivisibility breaks Greedy-Choice Property → use 0/1 Knapsack DP O(nW).

> **Exam Tip:** Examiner's Angle: 'Whole items only' = 0/1 Knapsack (use DP!); 'can be split' = Fractional Knapsack (Greedy by ratio is optimal!).

---

## Q100 — [Mguni Care Pkg • Part E] ★ Special: Care Pkg E (Greedy) (25 Marks)

**Prompt:**

[Mguni Q50 — Econet Call Centre Queue (Shortest-Job-First Greedy)]
Four support requests take 8, 3, 5, and 2 minutes. Econet wants the lowest average waiting time.
(a) State the greedy rule. [3]
(b) State the order of service. [3]
(c) Calculate each customer's waiting time (before service starts) and average for the greedy order. [8]
(d) Calculate total and average waiting time for the original order 8, 3, 5, 2. [5]
(e) Recommend whether Econet should use this rule, including any fairness concern. [6]

### Step 1 — (a) & (b) Shortest-Job-First (SJF) Rule & Order [6]
• (a) Greedy Rule: Always serve the request with the SHORTEST service time first (ascending duration) — minimizing how long every subsequent caller waits.
• (b) Optimal Service Order: 2 min → 3 min → 5 min → 8 min.

### Step 2 — (c) Greedy Waiting Times (Time Before Service Starts) [8]
• Customer 1 (2 min): waits 0 min
• Customer 2 (3 min): waits 2 min
• Customer 3 (5 min): waits 2 + 3 = 5 min
• Customer 4 (8 min): waits 2 + 3 + 5 = 10 min
• Total waiting time = 0 + 2 + 5 + 10 = 17 min | Average = 17 / 4 = 4.25 minutes.

### Step 3 — (d) Original Order (8, 3, 5, 2) Waiting Times [5]
• C1 (8): waits 0 | C2 (3): waits 8 | C3 (5): waits 11 | C4 (2): waits 16.
• Total waiting time = 0 + 8 + 11 + 16 = 35 min | Average = 35 / 4 = 8.75 minutes (more than DOUBLE the greedy average!).

### Step 4 — (e) Recommendation & Fairness Concern [6]
• Concern — STARVATION & UNKNOWABLE DURATION: Under pure SJF, complex/long support calls can starve indefinitely if short calls keep arriving, AND call durations are rarely known accurately beforehand.
• Recommendation: Use SJF ONLY with AGING (boosting priority of long-waiting callers) or separate fast-track queues (e.g., quick balance/PIN queries vs complex fault tickets) to capture speed without unfair starvation.

**Final Answer:** Rule: Shortest-Job-First (2, 3, 5, 8) | Greedy avg wait = 17/4 = 4.25 min vs Original = 35/4 = 8.75 min | Use fast-track queues or SJF + aging to prevent starvation.

> **Exam Tip:** Examiner's Angle (Mr. Mguni): Waiting time = time BEFORE service starts (first customer waits 0, NOT 2!). Always verify you didn't accidentally compute turnaround time!

---

## Q101 — [Mguni Care Pkg • Part F] ★ Special: Care Pkg F (Dijkstra) (25 Marks)

**Prompt:**

[Mguni Q54 — Econet One-Way Fibre Links (Directed Dijkstra)]
Fibre links are ONE-WAY (ms): S→A: 7, S→B: 2, B→A: 3, B→C: 8, A→C: 1, A→D: 4, C→D: 2, C→T: 6, D→T: 3.
(a) Explain how directed edges change relaxation compared with undirected edges. [4]
(b) Calculate the shortest distance from S to every node. [10]
(c) State the shortest path to T. [4]
(d) State which node is finalised THIRD. [3]
(e) Recommend whether Econet should add a direct S→T link of cost 12 ms, and justify. [4]

| Order / Locked | S | A | B | C | D | T |
| --- | --- | --- | --- | --- | --- | --- |
| 1st: S (0) | [0] | 7 (S) | 2 (S) | ∞ | ∞ | ∞ |
| 2nd: B (2) | [0] | 5 (B)* | [2] | 10 (B) | ∞ | ∞ |
| 3rd: A (5) | [0] | [5] | [2] | 6 (A)* | 9 (A) | ∞ |
| 4th: C (6) | [0] | [5] | [2] | [6] | 8 (C)* | 12 (C) |
| 5th: D (8) | [0] | [5] | [2] | [6] | [8] | 11 (D)* |
| 6th: T (11) | [0] | [5] | [2] | [6] | [8] | [11] |

### Step 1 — (a) Directed vs Undirected Relaxation [4]
• In a directed graph, when node u is finalised, you ONLY relax outgoing edges u → v leaving u — NEVER incoming edges v → u (since traffic cannot traverse a one-way fibre link backwards).

### Step 2 — (b) Step-by-Step Directed Dijkstra Trace from S [10]
• Init: S=0, A=∞, B=∞, C=∞, D=∞, T=∞.
1. Lock S (0): A = 7(S), B = 2(S).
2. Lock B (2): B→A(3): 2+3=5 < 7 ⇒ UPDATE A=5(B)! B→C(8) ⇒ C=10(B).
3. Lock A (5) [3rd finalised!]: A→C(1): 5+1=6 < 10 ⇒ UPDATE C=6(A)! A→D(4) ⇒ D=9(A).
4. Lock C (6): C→D(2): 6+2=8 < 9 ⇒ UPDATE D=8(C)! C→T(6) ⇒ T=12(C).
5. Lock D (8): D→T(3): 8+3=11 < 12 ⇒ UPDATE T=11(D)!
6. Lock T (11): No outgoing edges. Done!
Final Distances: S=0, B=2, A=5, C=6, D=8, T=11 ms.

### Step 3 — (c), (d) & (e) Shortest Path, 3rd Node & Direct-Link Verdict [11]
• (c) Shortest Path to T (backtrack T←D←C←A←B←S): S → B → A → C → D → T (2 + 3 + 1 + 2 + 3 = 11 ms).
• (d) Third finalised node: A (order: 1st S, 2nd B, 3rd A, 4th C, 5th D, 6th T).
• (e) DO NOT add S→T (12 ms) purely for latency — existing path is already faster (11 ms < 12 ms)! Only consider adding it if Econet specifically wants redundancy/failover against intermediate link cuts (since S→B→A→C→D→T has 5 hops).

**Final Answer:** Distances: S=0, B=2, A=5, C=6, D=8, T=11 ms | Path: S→B→A→C→D→T (11 ms) | 3rd finalised: A | Reject 12 ms link for speed (11 < 12), consider only for redundancy.

> **Exam Tip:** Examiner's Angle: Look at that 5-hop relaxation chain — EVERY single node's initial distance gets beaten by a multi-hop detour! Track finalisation order carefully for part (d).

---

## Q102 — [Mguni Care Pkg • Part F] ★ Special: Care Pkg F (Dijkstra) (25 Marks)

**Prompt:**

[Mguni Q58 — Econet Negative Costs (Why Dijkstra Fails on Negative Edges)]
Econet's directed network has S→A: 2, S→B: 3, and B→A: −2.
(a) Run Dijkstra from S and state the distance it reports for A. [5]
(b) State the true shortest distance from S to A. [4]
(c) Explain why Dijkstra fails with negative edges. [6]
(d) State the assumption that guarantees Dijkstra is correct. [5]
(e) Recommend what Econet should do about the negative edge, and justify. [5]

### Step 1 — (a) & (b) Faithful Dijkstra Trace vs True Shortest Path [9]
• (a) Dijkstra from S:
  – Init: S=0, A=∞, B=∞.
  – Lock S(0): A = 2(S), B = 3(S).
  – Lock A(2) [smallest unvisited!]: A is now permanently FINALISED at dist = 2.
  – Lock B(3): Even though B→A gives 3 + (−2) = 1 < 2, standard Dijkstra NEVER revisits/relaxes already-finalised node A!
  – Distance Dijkstra reports for A: 2 (WRONG!).
• (b) True Shortest Distance S → B → A: 3 + (−2) = 1.

### Step 2 — (c) & (d) Why Dijkstra Breaks & Its Core Assumption [11]
• (c) Why It Fails: Dijkstra's greedy proof assumes that once a vertex u with minimum tentative distance is finalised, NO future path through other unvisited vertices (which currently have dist ≥ dist[u]) can ever produce a smaller sum. A negative edge violates this monotonicity by letting a longer path (3) drop BELOW an already-locked distance (2 → 1)!
• (d) Required Precondition: ALL edge weights must be NON-NEGATIVE (w(u, v) ≥ 0 for every edge).

### Step 3 — (e) Recommendation for Econet [5]
• Replace Dijkstra with the BELLMAN-FORD ALGORITHM (O(V·E)), which relaxes every edge (V−1) times to find exact shortest paths with negative weights AND detects negative-weight cycles — OR remove/re-encode negative rebates so link metrics remain strictly non-negative if latency is being modelled.

**Final Answer:** Dijkstra reports A = 2 (WRONG — locks A permanently before exploring B→A) | True shortest distance S→B→A = 1 | Precondition: w(u,v) ≥ 0 | Use Bellman-Ford O(V·E).

> **Exam Tip:** Examiner's Angle: Run Dijkstra FAITHFULLY first (reporting 2!), then reveal true shortest distance (1) — the gap between 2 and 1 proves the failure!

---

## Q103 — [Mguni Care Pkg • Part F] ★ Special: Care Pkg F (Dijkstra) (25 Marks)

**Prompt:**

[Mguni Q59 — SWISS Dijkstra Pseudo-Code & Predecessor Reconstruction]
(a) Write the pseudo-code for Dijkstra's algorithm from memory. [10]
(b) State the input and output of your algorithm. [3]
(c) State the stopping condition and explain finiteness. [4]
(d) Modify your code to record the route (predecessor array) as well as distance. [4]
(e) Recommend how SWISS should store the flight graph, and justify. [4]

### Step 1 — (a) & (d) Complete Dijkstra Pseudo-Code (with Predecessor Tracking) [14]
Algorithm Dijkstra(G = (V, E), w, source):
  for each vertex v in V:
      dist[v] = INFINITY
      prev[v] = NULL              // (d) Route reconstruction array
      visited[v] = FALSE
  dist[source] = 0
  for step = 1 to |V|:
      u = unvisited vertex with minimum dist[u]
      if dist[u] == INFINITY: break    // remaining vertices unreachable
      visited[u] = TRUE
      for each neighbour v of u with edge (u, v):
          if not visited[v] and dist[u] + w(u, v) < dist[v]:
              dist[v] = dist[u] + w(u, v)   // relaxation
              prev[v] = u                   // (d) record best predecessor
  return dist[], prev[]
(To recover route to target t: follow t ← prev[t] ← prev[prev[t]] back to source, then reverse.)

### Step 2 — (b) & (c) Input, Output, Stopping Condition & Finiteness [7]
• (b) Input: Weighted graph G = (V, E) with non-negative weights w(u,v) ≥ 0 and starting vertex `source`. Output: `dist[]` (shortest distances from source to all v ∈ V) and `prev[]` (shortest-path tree).
• (c) Stopping Condition & Finiteness: Stops when all |V| vertices are marked visited (or minimum unvisited distance is ∞). Because each outer iteration marks exactly ONE previously unvisited vertex as visited and |V| is finite, the outer loop executes at most |V| times and EVERY vertex's adjacency list is finite ⇒ guaranteed termination!

### Step 3 — (e) Graph Storage Recommendation for SWISS [4]
• Recommend ADJACENCY LIST (combined with a Min-Heap priority queue): Airline route networks are SPARSE (most airports fly directly to only a handful of hubs, so E ≪ V²). Adjacency lists use only O(V + E) memory (vs O(V²) matrix wasted zeros) and let Dijkstra run in O((V + E) log V).

**Final Answer:** Full Dijkstra with dist[], visited[], prev[] relaxation; terminates in ≤ |V| iterations; store sparse flight network as an Adjacency List (O(V+E) space).

> **Exam Tip:** Examiner's Angle: Never forget initialization (`dist[v]=∞`, `dist[s]=0`) AND the relaxation inequality (`dist[u] + w(u,v) < dist[v]`) — they carry most of the pseudocode marks!

---

## Q104 — [Mguni Care Pkg • Part F] ★ Special: Care Pkg F (Dijkstra) (25 Marks)

**Prompt:**

[Mguni Q60 — Bulawayo Courier Scaling (Array vs Min-Heap Dijkstra)]
A courier network has V = 1,000 depots and E = 5,000 roads.
(a) Explain why Dijkstra's algorithm is a greedy algorithm. [5]
(b) Calculate the steps of the array version (V²) for V = 1,000. [4]
(c) Calculate the steps of the heap version using (V + E) log₂ V, taking log₂ 1,000 ≈ 10. [6]
(d) Compare the two and say which graph density favours each. [5]
(e) Recommend an implementation for the courier, and justify. [5]

### Step 1 — (a) Why Dijkstra Is Greedy [5]
• At every step, Dijkstra commits permanently to the locally best-looking choice — the unvisited vertex u with the SMALLEST tentative distance dist[u] — without ever revisiting or reconsidering u later. Because edge weights are non-negative, this greedy choice is provably globally optimal.

### Step 2 — (b) & (c) Step Count Calculations [10]
• (b) Array version O(V²): V² = 1,000² = 1,000,000 steps.
• (c) Min-Heap + Adjacency List O((V + E) log₂ V): (1,000 + 5,000) × 10 = 6,000 × 10 = 60,000 steps.

### Step 3 — (d) & (e) Density Trade-Off & Courier Recommendation [10]
• (d) Comparison: Heap version is 1,000,000 / 60,000 ≈ 16.7× faster here!
  – SPARSE graphs (E ≪ V², like road networks where average degree is small): Min-Heap + Adjacency List O((V + E) log V) wins dramatically.
  – VERY DENSE graphs (E ≈ V², e.g., complete graphs): Heap becomes O(V² log V) which is actually SLOWER than simple Array O(V²), so Array + Adjacency Matrix wins on dense graphs!
• (e) Recommend MIN-HEAP + ADJACENCY LIST for Bulawayo Courier: With V = 1,000 and E = 5,000 (average degree only 10, E = 5V ≪ V² = 1,000,000), the road network is very sparse, giving a ~16.7× speedup and huge memory savings.

**Final Answer:** Array O(V²) = 1,000,000 steps | Heap O((V+E)log₂V) = 60,000 steps (~16.7× faster!) | Sparse → Heap+Adj List; Dense (E≈V²) → Array | Recommend Heap+Adj List for Bulawayo Courier.

> **Exam Tip:** Examiner's Angle: Always point out the dense-graph crossover: when E ≈ V², Heap O((V+E) log V) degrades to O(V² log V), losing to Array O(V²)!

---
