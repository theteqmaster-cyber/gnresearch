# Breaking the Sorting Barrier for Directed Single-Source Shortest Paths

**Paper:** *Breaking the Sorting Barrier for Directed Single-Source Shortest Paths*  
**arXiv Identifier:** [arXiv:2504.17033](https://arxiv.org/abs/2504.17033)  
**Authors:** Ran Duan (Tsinghua), Jiayi Mao (Tsinghua), Xiao Mao (Stanford), Xinkai Shu (MPI for Informatics), Longhui Yin (Tsinghua)  
**Complexity Achieved:** Deterministic $\mathcal{O}(m \log^{2/3} n)$ time on directed graphs with real non-negative edge weights in the standard comparison-addition model.

---

## 1. Executive Summary & Significance

- **The Classical Barrier:** Since 1959, Dijkstra's algorithm (with Fibonacci heaps or relaxed heaps) running in $\mathcal{O}(m + n \log n)$ has been the gold standard for Single-Source Shortest Paths (SSSP) on general graphs with non-negative real weights. 
- **The Sorting Bottleneck:** Dijkstra's algorithm inherently outputs vertices in strictly sorted order of distances from the source $s$. In the comparison-addition model, sorting $n$ keys requires $\Omega(n \log n)$ comparisons, creating a seemingly insurmountable barrier for sparse graphs ($m = \mathcal{O}(n)$).
- **The Breakthrough:** This paper demonstrates that **Dijkstra's algorithm is not optimal for SSSP on directed graphs**. By computing distances without sorting all vertices, the algorithm achieves $\mathcal{O}(m \log^{2/3} n)$ time deterministically. It also stands as the first deterministic algorithm breaking $\mathcal{O}(m + n \log n)$ even for undirected graphs.

---

## 2. Core Concepts & Architecture

### 2.1 Graph Regularization
- Converts the arbitrary degree graph $G=(V, E)$ into a constant degree graph $G'$ where each vertex has in-degree and out-degree at most 2, with $\mathcal{O}(m)$ vertices and $\mathcal{O}(m)$ edges using zero-weight cycles.

### 2.2 Parameters
- $k := \lfloor \log^{1/3} n \rfloor$ (exploration / Bellman-Ford step bound)
- $t := \lfloor \log^{2/3} n \rfloor$ (chunk branching factor)
- Number of recursion levels: $L = \lceil (\log n) / t \rceil = \mathcal{O}(\log^{1/3} n)$.

### 2.3 BMSSP: Bounded Multi-Source Shortest Path
The core engine is a recursive routine $\text{BMSSP}(\ell, B, S)$:
- Given recursion level $\ell$, a frontier set of source vertices $S$ with $|S| \le 2^{\ell t}$, and an upper bound $B$.
- **Pivot Shrinking via `FindPivots`:** Runs a $k$-step Bellman-Ford-like exploration from $S$.
  - "Light" components (fewer than $k$ dependent vertices) are completed directly.
  - "Heavy" components (at least $k$ dependent vertices) allow shrinking the active frontier from $S$ down to a pivot set $P$ of size at most $|U| / k$.
- **Recursive Partitioning:** Uses a partial-sorting data structure $\mathcal{D}$ to batch process chunks of size $2^{(\ell - 1)t}$ into level $(\ell - 1)$ calls.
- Completes distances up to a determined boundary $B' \le B$.

---

## 3. Directory Contents

- [`Breaking_the_Sorting_Barrier_for_Directed_SSSP.pdf`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/Breaking_the_Sorting_Barrier_for_Directed_SSSP.pdf): Original publication preprint PDF downloaded from arXiv.
- [`source/`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source): Complete unpacked LaTeX source code from arXiv e-print:
  - [`main.tex`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source/main.tex) — Main document root.
  - [`preliminary.tex`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source/preliminary.tex) — Model, tie-breaking, and constant-degree reductions.
  - [`main_result.tex`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source/main_result.tex) — BMSSP algorithm, recursion analysis, and main theorem proof.
  - [`data_structure.tex`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source/data_structure.tex) — Partial-sorting heap-like data structure $\mathcal{D}$.
  - [`rebundle.tex`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source/rebundle.tex) — Rebundling and pivot exploration details.
  - [`references.bib`](file:///home/mphatic/Desktop/gnresearch/graphshortestpathsearch/source/references.bib) — Full bibliography.
