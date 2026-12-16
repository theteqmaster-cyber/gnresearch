# Draft 2: Algorithmic Feasibility & Theoretical Structure Focus

**Conference / Course Header:**  
*2026 Proceedings of the National University of Science and Technology (NUST) Department of Computer Science • SCS 2212 Graph Algorithms Task 3 Research Project*

---

# On the Practicality of Breaking the Sorting Barrier for Directed Shortest Paths: Feasibility Analysis, Graph Regularization Overheads, and Road-Network Limitations

**Authors:**  
Melissa S. Dube, Tanatswa B. Nyautore, Keith T. Mutabvuri, Fabilous Lashid, Tapiwa Chigome, Mphathisi Ndlovu, Tapiwanashe J. Tarusenga, Nyashadzashe Hondo, Siyabonga P. Khumalo, Hopewell Z. Ndlovu  
*Department of Computer Science, National University of Science and Technology (NUST), Bulawayo, Zimbabwe*  
Emails: {n02530726y, n02528783a, n02530153a, n02528843x, n02529721p, n02529052a, n02530828h, n02531734y, n02534243g, n02529618g}@students.nust.ac.zw

---

### Abstract
In 2025, Duan et al. resolved an open problem spanning six decades of algorithmic graph theory by presenting a deterministic $\mathcal{O}(m \log^{2/3} n)$-time algorithm for directed Single-Source Shortest Paths (SSSP) in the comparison-addition model, proving that Dijkstra's classical $\mathcal{O}(m + n \log n)$ bound is not asymptotically optimal. While the theoretical breakthrough is undeniable, implementing this algorithm within applied routing frameworks—such as municipal transport logistics and fleet dispatching—introduces formidable structural overheads. These include constant-degree cycle transformations, multi-element lexicographical tie-breaking tuples, multi-level recursive bounded multi-source shortest path (BMSSP) routines, and custom bucket-amortized data structures. This paper presents Chapters 1 through 3 of our comprehensive feasibility study: (I) introducing the theoretical dilemma of applying galactic-style shortest-path algorithms to transit networks, (II) conducting an in-depth literature review and structural dissection of the Duan et al. mathematical engine alongside Dijkstra's optimality limits, and (III) articulating a rigorous methodology combining algorithmic deconstruction, graph regularization overhead profiling, and baseline benchmarking on synthetic transport topologies.

**Keywords—** Shortest Path Algorithms, Dijkstra Optimality, Sorting Barrier, Graph Regularization, BMSSP, Algorithmic Feasibility, Transport Topologies, NUST SCS 2212.

---

## CHAPTER 1 (SECTION I): INTRODUCTION

### A. The Historic Breakthrough in Shortest Path Complexity
The Single-Source Shortest Path (SSSP) problem is among the most intensely scrutinized challenges in algorithmic graph theory. For an arbitrary directed graph $G = (V, E)$ with non-negative real edge weights, Dijkstra's 1959 algorithm [1]—augmented by the Fibonacci heap of Fredman and Tarjan in 1987 [2]—has long stood at $\mathcal{O}(m + n \log n)$. Because comparison-based sorting of $n$ arbitrary elements requires $\Omega(n \log n)$ comparisons, Dijkstra’s method was widely suspected to be universally optimal for sparse graphs ($m = \mathcal{O}(n)$).

In 2025, Duan, Mao, Mao, Shu, and Yin [3] broke this "sorting barrier," establishing a deterministic upper bound of:
$$\mathcal{O}\left(m \log^{2/3} n\right)$$
This landmark discovery proved that computing shortest path distances does not fundamentally require the global sorting of graph vertices.

### B. The Applied Research Problem: The Feasibility and Regularization Gap
Despite its mathematical elegance, the Duan et al. algorithm belongs to a class of theoretical constructs often colloquially termed "galactic algorithms"—methods that exhibit superior asymptotic scaling as $n \to \infty$, but whose real-world feasibility is severely hampered by structural prerequisites. Specifically, the 2025 algorithm relies on three fundamental transformations:
1. **Graph Regularization (The Degree-2 Gadget):** The theoretical proof strictly requires that all vertices have in-degree and out-degree at most 2. To satisfy this, any arbitrary graph $G=(V, E)$ must undergo a classical cycle substitution, replacing each vertex $v$ with a strongly connected cycle of zero-weight edges. For a road intersection with 4 incoming and 4 outgoing lanes, this gadget replaces 1 vertex with 8 auxiliary vertices and 8 internal edges. In an empirical routing application, this inflates the graph size by a factor of 3 to 4, substantially increasing memory allocations and destroying cache locality.
2. **Path Uniqueness & Extended Tie-Breaking:** To ensure that predecessor subgraphs maintain a strict tree structure without cycles, every tentative distance must be tracked as an extended lexicographical tuple $\langle l, \alpha, v_\alpha, \dots, v_1 \rangle$, adding scalar comparison overhead to every edge relaxation.
3. **Recursive BMSSP Mechanics:** Instead of a single monotonic priority queue, the algorithm coordinates $\mathcal{O}(\log^{1/3} n)$ nested recursion levels, each maintaining dynamic pivot sets and specialized partial-sorting heaps.

In municipal transit networks—such as passenger bus networks and courier distribution routes—computational efficiency, low memory footprint, and implementation maintainability are paramount. The central problem investigated in this project is whether the theoretical sorting-barrier breakthrough can be practically harnessed, or whether its structural regularization overhead renders it impractical for physical transport routing.

### C. Research Objectives
This project investigates the following objectives:
- **Objective 1:** Formally deconstruct the mathematical mechanisms of the 2025 Duan et al. paper, identifying all structural assumptions, graph transformations, and data structure invariants.
- **Objective 2:** Quantify the exact memory and pointer expansion overhead imposed by the degree-2 cycle regularization transformation on physical and synthetic road topologies.
- **Objective 3:** Implement an empirical Dijkstra baseline to establish the real-world performance threshold that any new SSSP method must surpass.
- **Objective 4:** Provide a critical feasibility ledger assessing whether a full or simplified variant of Duan et al. can be practically deployed in applied routing systems.

### D. Group Structure and Division of Work
Our investigation is executed by Group 4 (Department of Computer Science, NUST):
- **Theoretical Formalization:** Tanatswa B. Nyautore (assumptions and guarantees) & Melissa S. Dube (coordination).
- **Baseline Engineering:** Keith T. Mutabvuri (Dijkstra baseline implementation).
- **Feasibility & Architecture Assessment:** Fabilous Lashid (structural feasibility).
- **Synthetic Graph Generation:** Tapiwa Chigome (planar transport topologies).
- **Measurement & Evaluation:** Mphathisi Ndlovu (metrics design, verification, and analysis).
- **Documentation & Defence:** Tapiwanashe J. Tarusenga, Nyashadzashe Hondo, Siyabonga P. Khumalo, and Hopewell Z. Ndlovu.

---

## CHAPTER 2 (SECTION II): LITERATURE REVIEW & THEORETICAL FOUNDATIONS

### A. The Sorting Barrier and Decision-Tree Optimality
Dijkstra's algorithm [1] maintains a set of explored vertices $S$ and repeatedly extracts $u = \arg\min_{v \in V \setminus S} \hat{d}[v]$. Because every extracted vertex is settled in increasing order of true distance, Dijkstra inherently produces a sorted sequence of distances:
$$d(v_1) \le d(v_2) \le \dots \le d(v_n)$$
In 2024, Haeupler et al. [4] established a rigorous lower bound: any algorithm in the comparison-addition model that outputs vertices in sorted order of their distance from $s$ requires $\Omega(m + n \log n)$ operations. Thus, Dijkstra is provably optimal for *distance sorting*.

However, as highlighted by Duan et al. [3], **SSSP does not require sorting**. In transport routing, the destination distance $d(t)$ and predecessor path $\text{Pred}[t]$ are the only required outputs. If two disconnected neighborhoods have similar travel times from the city center, their relative ordering is irrelevant to routing correctness.

### B. Architectural Anatomy of the 2025 Duan et al. Algorithm
The Duan et al. framework breaks the $\Omega(n \log n)$ barrier through four interconnected algorithmic pillars:

#### 1. Graph Regularization to Constant Degree
To bound the execution cost of edge scans, the original graph $G = (V, E)$ is transformed into $G' = (V', E')$:
- Each vertex $v \in V$ is replaced by a directed cycle of vertices $\{x_{vw}\}$ interconnected with zero-weight directed edges.
- For every original directed edge $(u, v) \in E$, a directed edge $(x_{uv}, x_{vu})$ is created with weight $w(u, v)$.
- In $G'$, every vertex has in-degree and out-degree at most 2, while $|V'| = \mathcal{O}(m)$ and $|E'| = \mathcal{O}(m)$.

#### 2. The Bounded Multi-Source Shortest Path (BMSSP) Routine
The core recursive routine $\text{BMSSP}(\ell, B, S)$ operates on:
- Recursion level $\ell \in [0, \lceil (\log n) / t \rceil]$, where $t = \lfloor \log^{2/3} n \rfloor$.
- A frontier set of sources $S$ with $|S| \le 2^{\ell t}$.
- An upper distance boundary $B > \max_{x \in S} \hat{d}[x]$.

The routine deterministically returns an updated boundary $B' \le B$ and a completed vertex set $U$ such that either:
- **Successful Execution:** $B' = B$ (all relevant shortest paths are computed), or
- **Workload Partition:** $B' < B$, with $|U| = \Theta(k \cdot 2^{\ell t})$, where $k = \lfloor \log^{1/3} n \rfloor$.

#### 3. Frontier Compression via `FindPivots`
When the frontier $S$ becomes large, sorting it in a heap would take $\Theta(|S| \log |S|)$ time. Instead, the algorithm runs a localized Bellman-Ford search for $k = \lfloor \log^{1/3} n \rfloor$ iterations:
- **Light Vertices:** Subtrees with $< k$ vertices are resolved completely by the Bellman-Ford search without any heap operations.
- **Heavy Pivots:** Vertices whose shortest-path trees contain $\ge k$ vertices. Because each pivot accounts for at least $k$ unique vertices in the workload, there are at most $|U| / k$ such pivots.
- The active source set passed to the next recursive level is thus compressed from $S$ down to a pivot set $P$ of size at most $|U| / k$.

#### 4. The Specialized Bucketing Data Structure $\mathcal{D}$
To manage the compressed pivots, the authors design a custom data structure $\mathcal{D}$ supporting:
- $\text{Insert}(x, d)$: inserting a key with value $d$.
- $\text{ExtractMinBuckets}()$: returning a chunk of size $M = 2^{(\ell - 1)t}$ with minimal values.
- $\text{BatchPrepend}(L)$: efficiently prepending previously extracted elements whose distances were updated during recursive calls.

### C. Road Network Topologies vs. Arbitrary Directed Graphs
In real-world transport engineering, road networks already exhibit unique topological characteristics:
- **Natural Degree Boundedness:** Physical road networks already have an average degree $\approx 3.5$ and maximum degree $\le 6$. Subjecting an already degree-bounded road graph to the degree-2 cycle expansion triples memory usage without algorithmic benefit.
- **Metric Space Embedding:** Road edges satisfy triangle inequalities and geometric Euclidean constraints, allowing coordinate-guided heuristics (such as $A^*$ [5] and Contraction Hierarchies [6]) to outperform general-purpose SSSP algorithms by orders of magnitude.

---

## CHAPTER 3 (SECTION III): METHODOLOGY & EXPERIMENTAL FRAMEWORK

### A. Research Design & Methodological Workflow
Our methodology employs a combined theoretical-empirical approach structured across four phases:
1. **Mathematical Overhead Analysis:** Formal quantification of gadget expansion factors and theoretical crossover thresholds.
2. **Regularization Transformation Profiling:** Building an explicit graph converter that transforms arbitrary directed graphs into degree-2 cycle gadgets and measuring the resulting memory and cache penalties.
3. **Baseline Empirical Benchmarking:** Constructing a modular, high-precision Dijkstra benchmark engine across synthetic transport graph topologies.
4. **Feasibility Synthesis:** Evaluating the implementation complexity, constant factors, and operational feasibility of the 2025 algorithm.

```
+-----------------------------------------------------------------------+
| PHASE 1: Algorithmic Deconstruction (Tanatswa & Melissa)              |
| - Formalize BMSSP lemmas, invariants, and tie-breaking rules          |
+-----------------------------------+-----------------------------------+
                                    |
+-----------------------------------v-----------------------------------+
| PHASE 2: Graph Regularization Study (Fabilous & Tapiwa)               |
| - Implement G -> G' Degree-2 Cycle Gadget Converter                   |
| - Profile vertex/edge inflation and memory footprint                  |
+-----------------------------------+-----------------------------------+
                                    |
+-----------------------------------v-----------------------------------+
| PHASE 3: Empirical Benchmarking (Keith & Mphathisi)                   |
| - High-performance Heap Dijkstra baseline on synthetic road grids     |
| - Measure wall-clock latency, operation counts, cache behavior        |
+-----------------------------------+-----------------------------------+
                                    |
+-----------------------------------v-----------------------------------+
| PHASE 4: Synthesis & Crossover Evaluation (Full Group)                |
| - Synthesize feasibility report, trade-offs, and defense slides       |
+-----------------------------------------------------------------------+
```

### B. Graph Generation Suite (Tapiwa Chigome)
We generate controlled synthetic graph topologies representing transport environments:
- **Grid Topologies (Urban Road Mesh):** Directed $N \times M$ planar grid networks with edge probabilities modeling one-way and two-way urban corridors ($n \in [10^3, 10^6]$).
- **Random Planar Graphs:** Delaunay triangulations with random edge removals, preserving planarity and degree bounds ($3 \le d \le 6$).
- **Synthetic Density Ladders:** Graphs with constant $n = 50,000$ and variable $m/n \in [1.2, 10.0]$ to assess how density affects heap extraction pressure.

### C. Graph Regularization Converter & Overhead Profiling (Fabilous Lashid)
To directly evaluate the cost of Duan et al.'s constant-degree assumption, we implement a transformation pipeline:
- Input: Directed graph $G = (V, E)$.
- Output: Regularized graph $G' = (V', E')$ where each $v \in V$ is expanded into a zero-weight cycle.
- **Profiling Metrics:**
  - Vertex Expansion Ratio: $|V'| / |V|$.
  - Edge Expansion Ratio: $|E'| / |E|$.
  - Pointer Indirection Overhead: Cache lines traversed during adjacent edge relaxations.

### D. Benchmark Implementation & Metrics (Keith Mutabvuri & Mphathisi Ndlovu)
The benchmarking harness is constructed in Python 3.12 / C++20:
- **Algorithm Implementations:**
  - Baseline A: Standard Binary Min-Heap Dijkstra (`heapq` / `std::priority_queue`).
  - Baseline B: 4-ary Cache-Aligned Min-Heap Dijkstra.
- **Measurement Protocol:**
  - 30 warm-up runs followed by 50 measured SSSP executions from randomly sampled sources.
  - Metrics: Wall-clock runtime ($ms$), CPU cycles, heap operations (`Push`, `Pop`), and peak memory (RSS MB).
  - Validation: Exact distance equivalence checks ensuring zero divergence against analytical ground truth.

### E. Analytical Crossover Determination (Tanatswa Nyautore & Melissa Dube)
Using measured operational constants from the Dijkstra baseline and theoretical operation bounds extracted from Duan et al., we analytically model the crossover point $n^*$ where:
$$c_{\text{Dijkstra}} \cdot (m + n \log_2 n) = C_{\text{Duan}} \cdot m \log_2^{2/3} n$$
This provides an objective, mathematically grounded answer to whether the 2025 sorting-barrier breakthrough offers tangible advantages for real-world transport systems.
