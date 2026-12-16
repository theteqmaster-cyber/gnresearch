# Side-by-Side Analysis: SCS 2212 Group 4 Project Plan vs. 2025 Duan et al. Paper

**Subject:** Evaluation of Research Project Scope (*"Investigate when the shortest-path approach behind the 2025 sorting-barrier result offers an advantage over Dijkstra's algorithm"*) against *Breaking the Sorting Barrier for Directed Single-Source Shortest Paths* (Ran Duan et al., arXiv:2504.17033, 2025).

---

## 1. Executive Summary

Group 4’s research scope is **exceptionally well-conceived, scientifically mature, and methodologically sound**. 
Crucially, the plan demonstrates rare academic honesty by acknowledging that an asymptotic breakthrough ($\mathcal{O}(m \log^{2/3} n)$ vs $\mathcal{O}(m + n \log n)$) does **not** automatically translate to real-world performance gains, and by including a clear contingency plan.

However, putting this plan directly against the raw 2025 paper exposes major **theoretical and implementation bottlenecks** that the group must navigate carefully during execution.

---

## 2. Strengths of the Group Plan

### 1. The "Pragmatic Engineering" Perspective
- **The Core Question:** Asking *"When does this theoretical result offer an advantage, considering practical implementation costs?"* is the exact right question. Computer science history is full of algorithms that are asymptotically faster but practically unusable due to massive constant factors (e.g., the original Fibonacci heap vs. 4-ary heaps, or galactic algorithms like Coppersmith–Winograd matrix multiplication).
- **Academic Rigour:** The scope avoids sensationalizing the paper. It treats the 2025 result as a theoretical milestone while holding it to the standard of empirical benchmarking.

### 2. Built-In Risk Mitigation (The "Escape Hatch")
- The clause: *"If a faithful new-method implementation is beyond our scope, we will present theoretical analysis and Dijkstra benchmarks, clearly stating that we did not experimentally compare both methods"* is **vital**. 
- The 2025 paper is an extraordinarily dense 35+ page theoretical paper. Guaranteeing deliverables even if the paper's full implementation proves too heavy ensures the group will not fail the course deadline.

### 3. Clear, Balanced Role Division
- The assignment of roles (Tanatswa on paper assumptions, Keith on Dijkstra baseline, Fabilous on feasibility, Tapiwa on graph generation, Mphathisi on fair metrics) aligns naturally with the scientific method: theory $\to$ baseline $\to$ testbed $\to$ measurement $\to$ synthesis.

### 4. Honest Data Boundary
- Declaring upfront that synthetic road-like graphs are used rather than claiming proprietary ZUPCO or courier data prevents ethical and data-integrity pitfalls.

---

## 3. Weaknesses & Critical Pitfalls to Address

### 1. The "Implementation Trap" (Feasibility Risk for Fabilous & Team)
- **Paper Reality:** The 2025 algorithm is not a minor variation of Dijkstra. It requires:
  1. A graph transformation expanding every vertex into a zero-weight cycle of degree $\le 2$ (tripling the graph size and destroying CPU cache locality).
  2. Multi-level path tie-breaking tuples $\langle \text{length}, \text{hop-count}, v_k, \dots \rangle$.
  3. `FindPivots` subroutines running localized $k$-hop Bellman-Ford searches.
  4. A multi-level recursive divide-and-conquer data structure $\mathcal{D}$ supporting batch-prepend and partial sorting across $L = \lceil (\log n) / \log^{2/3} n \rceil$ levels.
- **The Pitfall:** Writing a 100% faithful implementation from scratch in C++ or Python within a university semester is a massive software engineering undertaking.
- **Recommendation:** Fabilous should quickly establish a **"Simplified / Hybrid" implementation** (e.g., using the core intuition of running a $k$-step Bellman-Ford to settle local light vertices, then passing heavy pivots to a priority queue) rather than drowning in the paper's multi-level bucket data structure.

### 2. The Asymptotic "Crossover Point" Reality
- **The Math:** Let's compare $\log_2 n$ vs $\log_2^{2/3} n$ on realistic graph sizes:
  - For $n = 10,000$ (small town): $\log_2(10^4) \approx 13.3$, while $13.3^{2/3} \approx 5.6$ (theoretical speedup: $\approx 2.4\times$).
  - For $n = 1,000,000$ (major city network): $\log_2(10^6) \approx 20$, while $20^{2/3} \approx 7.4$ (theoretical speedup: $\approx 2.7\times$).
- **The Constant Factor Overhead:** The constant factor $C$ in front of $\mathcal{O}(m \log^{2/3} n)$ involves recursion stacks, tree validations, and bucket reorganizations, easily making it $20\times$ to $100\times$ larger than Dijkstra's ultra-compact inner loop.
- **The Result:** The crossover point where the 2025 algorithm beats Dijkstra in actual wall-clock milliseconds is likely at $n > 10^{15}$ (graphs larger than the entire World Wide Web)!
- **The Defense Strategy:** The group should not be discouraged by this! Presenting a theoretical and empirical proof that **"Dijkstra remains undefeated in practice despite being theoretically beaten"** is a brilliant, high-scoring conclusion.

### 3. SSSP vs. Real-World Routing (Point-to-Point Mismatch)
- **Context Mismatch:** The group states *"Transport and delivery services use shortest-path calculations to support route planning."*
- **The Nuance:** In delivery/transport, 95% of queries are **Point-to-Point ($s \to t$)**, not Single-Source All-Destinations (SSSP: $s \to \text{all } v$).
- **Why this hurts the 2025 algorithm:**
  - Dijkstra can stop early the exact moment target $t$ is extracted from the queue (exploring only a fraction of the graph).
  - The 2025 algorithm operates in batch divide-and-conquer phases; it cannot easily do early stopping for a specific target $t$.
  - Real transport systems use **Contraction Hierarchies, A\* with Landmarks (ALT), or Transit Node Routing**, which beat Dijkstra by $1,000\times$ using precomputation.
- **Recommendation:** Group 4 must explicitly clarify this in their report: distinguish between global one-to-all routing (reachability/dispatch matrices) vs. one-to-one route navigation.

### 4. Synthetic Graph Generation (Tapiwa's Task)
- If Tapiwa generates classic random graphs (Erdős–Rényi $G(n, p)$), the algorithm's behavior will not reflect transport networks at all.
- Road networks have distinct properties:
  - Planar or near-planar (overpasses/tunnels).
  - Low average degree ($3 \le \text{degree} \le 5$).
  - High diameter / large hop counts.
- **Recommendation:** Use grid graphs, Delaunay triangulations, or synthetic planar graphs with non-negative Euclidean weights to honestly simulate road networks.

---

## 4. Suggested 3-Tier Execution Roadmap for Group 4

To ensure every member has clear deliverables for the report and defence:

| Phase / Tier | Focus | Lead Member(s) | Output |
| :--- | :--- | :--- | :--- |
| **Tier 1: Theoretical Analysis** | Assumptions, guarantees, tie-breaking, constant factors, and crossover point calculations. | Tanatswa & Fabilous | Detailed report chapter on why Dijkstra is technically sub-optimal in theory, but where the constant factors lie. |
| **Tier 2: Baseline Benchmarking** | Robust implementation of Dijkstra with Binary Heap and 4-ary / Fibonacci Heap. | Keith & Mphathisi | Benchmarks showing how Dijkstra scales across varied $n$ ($10^2$ to $10^6$) and densities. |
| **Tier 3: Realistic Graph Suite & Heuristic** | Realistic road-like grid graphs + a simplified "Bellman-Ford Pivot Filter" prototype. | Tapiwa & Fabilous | Comparative charts, wall-clock timing, and memory footprints. |
| **Synthesis & Defence** | Final report, slides, and individual contribution statements. | Melissa & Whole Group | Polished report and defence presentation. |
