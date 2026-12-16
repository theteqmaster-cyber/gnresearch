# Draft 1: Empirical & Systems Focus

**Conference / Course Header:**  
*2026 Proceedings of the National University of Science and Technology (NUST) Department of Computer Science • SCS 2212 Graph Algorithms Task 3 Research Project*

---

# Benchmarking Dijkstra's Algorithm Against the 2025 Sorting-Barrier Breakthrough in Directed Transport Topologies: Theory, Overhead, and Practical Crossover

**Authors:**  
Melissa S. Dube, Tanatswa B. Nyautore, Keith T. Mutabvuri, Fabilous Lashid, Tapiwa Chigome, Mphathisi Ndlovu, Tapiwanashe J. Tarusenga, Nyashadzashe Hondo, Siyabonga P. Khumalo, Hopewell Z. Ndlovu  
*Department of Computer Science, National University of Science and Technology (NUST), Bulawayo, Zimbabwe*  
Emails: {n02530726y, n02528783a, n02530153a, n02528843x, n02529721p, n02529052a, n02530828h, n02531734y, n02534243g, n02529618g}@students.nust.ac.zw

---

### Abstract
Single-source shortest path (SSSP) computation is the algorithmic backbone of modern transit scheduling, freight distribution, and turn-by-turn road navigation. For more than six decades, Dijkstra’s algorithm—achieving $\mathcal{O}(m + n \log n)$ time when paired with a Fibonacci heap—stood as the unchallenged gold standard on general directed graphs with non-negative real weights. In April 2025, Duan et al. presented a landmark theoretical breakthrough, proving that Dijkstra's algorithm is not optimal by establishing a deterministic $\mathcal{O}(m \log^{2/3} n)$ bound in the comparison-addition model. While celebrated in theoretical computer science, asymptotic superiority does not inherently guarantee practical wall-clock efficiency on realistic physical transport networks. This paper investigates the empirical and systems-level gap between Dijkstra’s classical priority-queue implementation and the 2025 sorting-barrier result. We formalize Chapters 1 through 3 of our investigation: providing (I) the problem motivation and research objectives contextualized to transport networks, (II) a comprehensive literature review contrasting Dijkstra's total-ordering paradigm against Duan et al.’s bounded multi-source shortest path (BMSSP) technique, and (III) an experimental methodology utilizing synthetic planar-grid road proxies, heap-based baselines, and a hybrid Bellman-Ford pivot-filtering prototype to measure wall-clock latency, operation counts, and the theoretical crossover point.

**Keywords—** Single-Source Shortest Paths (SSSP), Dijkstra's Algorithm, Sorting Barrier, Graph Algorithms, BMSSP, Transport Routing, Empirical Complexity, Benchmark.

---

## CHAPTER 1 (SECTION I): INTRODUCTION

### A. Background and Problem Statement
Graph shortest path computation represents one of the foundational cornerstones of discrete algorithms and operations research. Given a directed graph $G = (V, E)$ with $|V| = n$ vertices, $|E| = m$ edges, and a non-negative edge weight function $w: E \to \mathbb{R}_{\ge 0}$, the Single-Source Shortest Path (SSSP) problem seeks the minimum cumulative path weight from a designated origin $s \in V$ to every accessible vertex in $V$. 

Since its introduction in 1959 by Edsger W. Dijkstra [1], Dijkstra's algorithm has served as the default paradigm for solving SSSP with non-negative edge costs. When paired with advanced priority queue structures—such as the Fibonacci heap [2] or relaxed heaps [3]—Dijkstra’s algorithm operates with an asymptotic bound of:
$$T_{\text{Dijkstra}}(m, n) = \mathcal{O}(m + n \log n)$$
In sparse networks characteristic of physical infrastructure (where $m = \mathcal{O}(n)$), the runtime is asymptotically dominated by the $\Theta(n \log n)$ priority-queue extraction overhead. 

For 66 years, the $\Omega(n \log n)$ barrier was widely suspected to represent an insurmountable information-theoretic limit for SSSP in the comparison-addition model. In April 2025, however, Duan, Mao, Mao, Shu, and Yin [4] published a historic result: a deterministic algorithm solving directed SSSP in:
$$T_{\text{Duan}}(m, n) = \mathcal{O}(m \log^{2/3} n)$$
This breakthrough fundamentally dismantled the prevailing assumption that Dijkstra’s algorithm is optimal for directed SSSP.

### B. Motivation: The Practical Systems Dilemma in Transport Networks
In municipal transit planning, municipal bus scheduling (e.g., urban commuter networks like ZUPCO), and last-mile freight logistics, pathfinding engines execute millions of shortest-path queries daily. In these operational settings, asymptotic time complexity ($\mathcal{O}$-notation) tells only part of the story. A critical divergence frequently occurs between theoretical asymptotic bounds and empirical execution speed due to three major systems phenomena:
1. **Hidden Constant Factors:** The $\mathcal{O}(m \log^{2/3} n)$ algorithm relies on multi-level recursive divide-and-conquer, vertex cycle expansions to enforce maximum degree $\le 2$, and specialized partial-sorting buckets. The multiplicative constants hidden inside the big-$\mathcal{O}$ notation are substantial.
2. **CPU Cache Locality and Memory Hierarchy:** Dijkstra's algorithm implemented with a 4-ary flat array heap exhibits tight spatial and temporal locality. Conversely, recursive pointer-heavy graph expansions incur severe CPU cache misses and TLB degradation.
3. **The Asymptotic Crossover Horizon:** For any practical network size (e.g., $n = 10^4$ to $10^6$ road intersections), $\log_2(n)$ ranges from $13.3$ to $20.0$, while $\log_2^{2/3}(n)$ ranges from $5.6$ to $7.4$. The theoretical speedup factor is merely $2.4\times$ to $2.7\times$. If the constant factor of the 2025 method is even $10\times$ larger than Dijkstra's inner loop, the crossover point where the new algorithm surpasses Dijkstra may reside well beyond any physically realizable graph.

### C. Research Questions and Objectives
This research project addresses the following primary research questions:
- **RQ1:** Under what graph sizes ($n$) and edge densities ($m/n$) does the theoretical speedup of the 2025 sorting-barrier algorithm overcome its internal algorithmic overhead compared to heap-based Dijkstra?
- **RQ2:** How severely do the graph-expansion requirements of Duan et al. (cycle gadgets enforcing degree $\le 2$) degrade hardware cache efficiency relative to raw graph representations?
- **RQ3:** Can a practical hybrid heuristic—combining localized Bellman-Ford rounds to purge "light" vertices with priority-queue extractions for "heavy" pivots—yield tangible wall-clock improvements on transport-style topologies?

### D. Group Contributions
To answer these questions, our team conducts a coordinated empirical and analytical study:
1. **Theoretical Formalization:** We deconstruct the assumptions, tie-breaking mechanisms, and recursion invariants of the 2025 Duan et al. paper [4].
2. **Baseline Implementation:** We construct an optimized, instrumentation-ready Dijkstra baseline utilizing both standard binary min-heaps and cache-conscious array heaps.
3. **Synthetic Transport Testbed:** We develop a synthetic graph generation suite modeling realistic transport topologies (planar grids, degree-bounded road meshes, and varying density distributions).
4. **Empirical Benchmarking & Crossover Modeling:** We design an experimental measurement framework tracking wall-clock execution time, comparison counts, memory consumption, and analytical crossover projections.

---

## CHAPTER 2 (SECTION II): LITERATURE REVIEW & THEORETICAL FOUNDATIONS

### A. The Evolution of Single-Source Shortest Paths
The quest for optimal shortest-path algorithms has driven decades of data-structure innovations:
- **Dijkstra’s Algorithm (1959):** The standard algorithm greedily selects the unsettled vertex with the minimal tentative distance. Using an unsorted array, Dijkstra achieved $\mathcal{O}(n^2)$; binary heaps [1] improved this to $\mathcal{O}((m + n) \log n)$.
- **The Fibonacci Heap Revolution (1987):** Fredman and Tarjan [2] introduced the Fibonacci heap, reducing the amortized cost of `Decrease-Key` operations to $\mathcal{O}(1)$ while maintaining `Extract-Min` at $\mathcal{O}(\log n)$, yielding the benchmark bound of $\mathcal{O}(m + n \log n)$.
- **Specialized Graph and Weight Models:** Thorup [5] broke the $\Omega(n \log n)$ sorting barrier for *undirected* integer-weighted graphs in $\mathcal{O}(m)$ time within the RAM model. For *directed* integer graphs, Thorup [6] established an $\mathcal{O}(m + n \log \log \min\{n, C\})$ bound, where $C$ is the maximum edge weight.
- **The Comparison-Addition Model:** When edge weights are arbitrary real numbers, algorithms are strictly restricted to addition and comparison operations. In this classical model, Pettie and Ramachandran [7] designed an optimal hierarchy-based SSSP algorithm for undirected graphs running in $\mathcal{O}(m \alpha(m, n) + \min\{n \log n, n \log \log r\})$, where $r$ bounds edge weight ratios.

### B. The Sorting Barrier: Why Dijkstra is Bound to $\Omega(n \log n)$
The sorting barrier stems from an inherent property of Dijkstra's greedy selection:
- At every step, Dijkstra extracts the globally closest unvisited vertex from the priority queue. Consequently, vertices are finalized in **strictly monotonically non-decreasing order** of their true distances from the source $s$:
  $$d(v_{\pi(1)}) \le d(v_{\pi(2)}) \le \cdots \le d(v_{\pi(n)})$$
- In the algebraic decision-tree and comparison models, determining the permutation $\pi$ that sorts $n$ arbitrary real keys requires at least:
  $$\Omega(n \log n) \text{ comparisons.}$$
- In 2024, Haeupler, Hladík, Rozhoň, Tarjan, and Tětek (HHRTT) [8] proved that Dijkstra's algorithm is strictly optimal **if the algorithm is required to output vertices ordered by distance**.
- **The Core Distinction:** Crucially, the definition of SSSP does *not* require a sorted output; it demands only the scalar values $d(v)$ and predecessor pointers $\text{Pred}[v]$. Forcing a total ordering across independent graph components is unnecessary computational overhead.

### C. The 2025 Breakthrough: Duan et al. ($\mathcal{O}(m \log^{2/3} n)$)
Duan et al. [4] bypassed the sorting barrier by formulating the **Bounded Multi-Source Shortest Path (BMSSP)** problem:
1. **Frontier Pruning via Pivots:** In classical Dijkstra, the active frontier $S$ in the heap may grow to $\Theta(n)$. Instead of maintaining a total order over $S$, Duan et al. perform a $k$-hop exploration using a localized Bellman-Ford routine (`FindPivots`), where $k = \lfloor \log^{1/3} n \rfloor$:
   - **Light Vertices:** Vertices whose shortest paths visit fewer than $k$ dependent nodes are settled completely during the Bellman-Ford phase, requiring zero sorting operations.
   - **Heavy Vertices (Pivots):** Vertices rooted at shortest path subtrees containing $\ge k$ vertices. Because each heavy pivot accounts for at least $k$ unique vertices, the number of active pivots is strictly bounded by $|U| / k$. The active frontier is compressed by a factor of $1/k$.
2. **Recursive Divide-and-Conquer Bucketing:** Rather than global heaps, the algorithm partitions distances into bounded intervals across $L = \lceil (\log n) / t \rceil$ recursive levels, where $t = \lfloor \log^{2/3} n \rfloor$. A custom bucketing data structure $\mathcal{D}$ supports batch prepending and coarse-grained partial sorting.
3. **Complexity Balance:** Balancing the $k$-step exploration cost with the $\mathcal{D}$-structure maintenance yields the final deterministic runtime of $\mathcal{O}(m \log^{2/3} n)$.

### D. Practical Shortest Paths in Physical Road Networks
In geographic information systems (GIS) and transportation engineering, road networks exhibit structural properties distinct from arbitrary directed graphs:
- **Planarity and Bounded Degree:** Physical intersections rarely exceed degree 4 to 6.
- **Speedup Techniques:** Production engines rarely run raw Dijkstra. They rely on Contraction Hierarchies (CH) [9], A* with Landmarks (ALT) [10], or Transit Node Routing [11], achieving query times in microseconds via offline precomputation.
- **SSSP vs. Point-to-Point ($s \to t$):** While Duan et al. address one-to-all SSSP, freight and passenger navigation primarily demand one-to-one queries, where bidirectional Dijkstra terminates as soon as the forward and backward search frontiers meet.

---

## CHAPTER 3 (SECTION III): METHODOLOGY & EXPERIMENTAL FRAMEWORK

### A. Experimental Architecture and Research Paradigm
Our empirical investigation adopts a 3-tier comparative framework designed to balance mathematical rigor with software engineering feasibility:
1. **Tier 1 (Analytical Modeling):** Mathematical formulation of the operation counts and asymptotic crossover functions between $\mathcal{O}(m + n \log n)$ and $\mathcal{O}(m \log^{2/3} n)$.
2. **Tier 2 (Dijkstra Baseline Suite):** Implementation of highly optimized Dijkstra variants (standard binary heap vs. flat contiguous array 4-ary heap) with comprehensive profiling instrumentation.
3. **Tier 3 (Hybrid Bellman-Ford Pivot Prototype):** Implementation of an engineered hybrid heuristic embodying Duan et al.’s core intuition: executing an initial $k$-step Bellman-Ford local sweep to purge small local components before pushing remaining boundary vertices into a priority queue.

```
+---------------------------------------------------------------+
|                   Synthetic Graph Generator                   |
|   (Tapiwa: 2D Planar Grids, Road Topologies, Erdős–Rényi)     |
+-------------------------------+-------------------------------+
                                |
        +-----------------------+-----------------------+
        v                                               v
+-------------------------------+   +-------------------------------+
|      Tier 2: Baseline         |   |    Tier 3: Practical Hybrid   |
|   Heap-Based Dijkstra (Keith) |   |  Bellman-Ford + Pivots (Fab)  |
+---------------+---------------+   +---------------+---------------+
                |                                   |
                +-----------------------+-----------+
                                        v
                    +---------------------------------------+
                    |    Measurement & Metrics Engine       |
                    |   (Mphathisi: Time, Keys, Memory)     |
                    +-------------------+-------------------+
                                        |
                                        v
                    +---------------------------------------+
                    |   Analytical Crossover Model          |
                    |  (Tanatswa & Melissa: Crossover N)    |
                    +---------------------------------------+
```

### B. Graph Topology Generation (Tapiwa Chigome)
To serve as an honest proxy for urban and regional transport networks without relying on proprietary commercial data, we construct three synthetic graph families:
1. **Planar 2D Grid Networks (Road Proxies):** $W \times H$ lattice grids with directed edges, perturbed coordinates, and non-negative Euclidean weights, simulating urban street layouts ($n \in [10^2, 10^6]$, average degree $\bar{d} \approx 4$).
2. **Constrained Planar Delaunay Triangulations:** Meshes representing irregular regional road networks with varied node densities.
3. **Random Directed Graphs (Erdős–Rényi $G(n, p)$):** Control graphs with constant average degree ($p = c/n$) to isolate the effect of planarity vs. arbitrary topology.

### C. Algorithmic Implementation Details
1. **Dijkstra Baseline (Keith Mutabvuri):**
   - Implemented in Python 3.12 (with NumPy array acceleration) and native C++20 for cache-level comparison.
   - Utilizes `std::priority_queue` with lazy deletion and an indexed flat 4-ary min-heap.
2. **Hybrid Pivot-Filter Prototype (Fabilous Lashid):**
   - Implements parameter $k = \lfloor \log^{1/3} n \rfloor$.
   - Executes $k$ iterations of localized edge relaxations from source $s$.
   - Partitions vertices into settled nodes and boundary pivots, evaluating whether pre-settling local clusters reduces overall priority queue insertions.

### D. Measurement Metrics and Statistical Verification (Mphathisi Ndlovu)
To ensure rigorous, replicable comparisons, the benchmarking harness evaluates:
- **Wall-Clock Latency ($T_{\text{exec}}$):** High-resolution CPU execution time averaged over $K = 50$ randomized source selections per graph instance.
- **Key Comparisons & Heap Operations:** Hardware-independent counters tracking `Push`, `Pop`, `Decrease-Key`, and distance comparison counts.
- **Peak Memory Footprint (RSS):** Tracking maximum resident set size in megabytes.
- **Distance Correctness Verification:** Automated assertion verifying:
  $$\forall v \in V: |d_{\text{test}}(v) - d_{\text{baseline}}(v)| < 10^{-9}$$

### E. Analytical Crossover Point Formulation (Tanatswa Nyautore & Melissa Dube)
To determine the theoretical intersection point $n^*$, we model total operations as:
$$T_{\text{Dijkstra}}(n) = c_1 \cdot m + c_2 \cdot n \log_2 n$$
$$T_{\text{Duan}}(n) = C_1 \cdot m \log_2^{2/3} n + C_2 \cdot n \log_2^{2/3} n$$
By evaluating the constant factor lower bounds $C_1, C_2 \gg c_1, c_2$ through structural operation counting (degree-2 cycle expansions, bucket array passes, and tree checks), we derive the empirical range of $n$ required for the sorting-barrier result to manifest real-world benefits.
