# SCS 2212: Design and Analysis of Algorithms — Master Study Deck
**National University of Science and Technology (NUST)**  
*Compiled for personalized revision from LTrack sessions, Notak notes, and Ulwazi library modules.*

---

# LECTURE 1: Why Algorithm Analysis & Design is Necessary
**Lecturer:** Mr K.G. Mahute | **Venue:** Part 2 Lab

### Slide 1: Core Premise & Definition of Correctness
> *"An algorithm is correct if, and only if, for every valid input it produces the expected output. If it fails for even one edge case, it is mathematically incorrect."*
- **Problem vs Algorithm:** A problem is a computational task (e.g., sort a list). An algorithm is the exact recipe of operations that produces the solution.
- **The Chef Analogy:** A human cooking recipe tolerates ambiguity (*"season to taste"*, *"bake until golden"*). A computer CPU tolerates zero ambiguity—every instruction must be computable and deterministic.

### Slide 2: The 6 Defining Characteristics of an Algorithm (EXAM STAPLE: Question 1)
1. **Definiteness:** Each step must be clear and unambiguous (only one interpretation).
2. **Input:** Accepts zero or more well-defined inputs.
3. **Output:** Produces at least one well-defined output related to the input.
4. **Finiteness:** Must terminate after a countable, finite number of steps.
5. **Effectiveness:** Every operation must be feasible and basic enough to run in finite time.
6. **Language Independence:** Logic exists independent of syntax (C, Java, Python, or pseudocode).

### Slide 3: Proving Efficiency — Math vs Code
- **Why Clock Timing (Benchmarking) Fails:** Wall-clock time varies based on CPU clock speed, RAM bandwidth, background OS processes, and compiler flags. It is not machine-independent.
- **Asymptotic Math:** Counts fundamental operations as a function of input size $n$ as $n \to \infty$.
- **Hidden Concept Revealed (The Bridge):** Every loop in code is literally a mathematical summation. A loop running $n$ times with 3 operations inside is $\sum_{i=1}^n 3 = 3n$. Math is just a closed-form formula for the code!

### Slide 4: Modularity & Preventing Single Points of Failure
- **The Banking Software Analogy:**
  - Balance Inquiry | Cash Withdrawal | Statement Generator | Fund Transfer
- **Why Modularity Matters:** If the Statement Generator runs a heavy $O(n^2)$ sorting routine and crashes under load, the core Cash Withdrawal module must remain fully functional.
- **Education 5.0:** Lecturers provide direction; deep comprehension occurs when students build working artifacts from their ideas.

### Slide 5: Lecture 1 Checkup Quiz (5 Active Recall Questions)
1. **Q: What are the 6 mandatory characteristics of an algorithm?**  
   *A:* Definiteness, Input, Output, Finiteness, Effectiveness, Language Independence.
2. **Q: Why is empirical clock-timing flawed for algorithm evaluation?**  
   *A:* It depends on machine hardware, operating system load, and compiler settings rather than the inherent algorithmic complexity.
3. **Q: If an algorithm passes 999,999 test cases but loops infinitely on 1 edge case, is it correct?**  
   *A:* No. Correctness requires halting and correct output for *all* valid inputs.
4. **Q: Why do we enforce modularity in software like banking apps?**  
   *A:* To eliminate central points of failure so that a failure in a heavy module doesn't bring down critical services.
5. **Q: What are the two distinct pillars of algorithm study?**  
   *A:* **Design** (the strategy: Greedy, D&C, DP) and **Analysis** (evaluating Time and Space complexity).

---

# LECTURE 2: Asymptotic Notations & Complexity Analysis
**Lecturer:** Mr M. Mguni | **Source:** Session 3

### Slide 1: The Core Philosophy of Growth
> *"Big-O is not a time in seconds—it is the geometric shape of growth."*
- As $n \to \infty$, constant coefficients and startup noise fade away. Only the dominant growth trajectory matters.

### Slide 2: The Three Basic Shapes & Growth Hierarchy
- **Flat — $O(1)$:** Work does not change regardless of input size (e.g., `arr[0]`).
- **Diagonal — $O(n)$:** Work grows linearly 1:1 with input (single loop).
- **Steep — $O(n^2)$:** Work squares (nested loops, Bubble sort).
- **The Ladder of Growth:**  
  $$O(1) < O(\log n) < O(n) < O(n \log n) < O(n^2) < O(n^3) < O(2^n) < O(n!)$$
- **Hidden Concept Revealed ($\log_2 n$):** $\log_2 n$ physically represents how many times you can cut an array of size $n$ in half until 1 item remains. For $n = 1,000,000$, $\log_2(1,000,000) \approx 20$.

### Slide 3: Formal Mathematical Definitions
- **Big-O (Upper Bound / Ceiling):**  
  $0 \le f(n) \le c \cdot g(n)$ for all $n \ge n_0$.
- **Big-Omega (Lower Bound / Floor):**  
  $0 \le c \cdot g(n) \le f(n)$ for all $n \ge n_0$.
- **Big-Theta (Tight Bound / Sandwich):**  
  $c_1 \cdot g(n) \le f(n) \le c_2 \cdot g(n)$ for all $n \ge n_0$.
- **Hidden Concept Revealed ($c$ and $n_0$):** $c$ scales for hardware speed differences; $n_0$ establishes the threshold where initial hardware setup noise stops mattering.

### Slide 4: The 9-Mark Exam Proof Masterclass
**Problem:** Prove $f(n) = 4n + 2$ is $O(n)$, $\Omega(n)$, and $\Theta(n)$.
1. **Big-O Proof:**  
   Need $4n + 2 \le c \cdot n$ for all $n \ge n_0$.  
   Assume $n \ge 1 \implies 2 \le 2n$.  
   $4n + 2 \le 4n + 2n = 6n$.  
   $\therefore$ Choose $c = 6, n_0 = 1 \implies f(n) = O(n)$.
2. **Big-Omega Proof:**  
   Need $4n + 2 \ge c \cdot n$ for all $n \ge n_0$.  
   For $n \ge 0$, $4n + 2 \ge 4n$.  
   $\therefore$ Choose $c = 4, n_0 = 0 \implies f(n) = \Omega(n)$.
3. **Big-Theta Proof:**  
   $4n \le 4n + 2 \le 6n$ for all $n \ge 1$.  
   $\therefore$ With $c_1 = 4, c_2 = 6, n_0 = 1 \implies f(n) = \Theta(n)$.

### Slide 5: The 3 Rules & The Hidden Worst-Case Trap
1. **Drop Constants:** $500n \to O(n)$.
2. **Drop Lower-Order Terms:** $n^2 + 1000n + 50000 \to O(n^2)$.
3. **Establish Worst Case:** Focus on the maximum operations for adversarial inputs.
- **Hidden Trap:** Big-O is NOT synonymous with "worst-case". Big-O is an upper bound on *any* function (you can have Big-O of best-case, e.g. Insertion Sort best-case is $O(n)$).

### Slide 6: Lecture 2 Checkup Quiz (5 Active Recall Questions)
1. **Q: State the formal mathematical definition of Big-O.**  
   *A:* There exist positive constants $c$ and $n_0$ such that $0 \le f(n) \le c \cdot g(n)$ for all $n \ge n_0$.
2. **Q: For $f(n) = 3n^2 + 5n \log n + 7$, find $c$ and $n_0$ to prove $O(n^2)$.**  
   *A:* For $n \ge 1$, $\log n \le n \implies 5n \log n \le 5n^2$ and $7 \le 7n^2$. Sum = $3n^2 + 5n^2 + 7n^2 = 15n^2$. Choose $c = 15, n_0 = 1$.
3. **Q: What is the difference between Big-Omega ($\Omega$) and Big-Theta ($\Theta$)?**  
   *A:* $\Omega$ is a lower bound (floor); $\Theta$ is a tight bound (both ceiling and floor match).
4. **Q: True or False: "Big-O always means worst-case runtime."**  
   *A:* False. Big-O is a mathematical upper bound applicable to best, average, or worst-case functions.
5. **Q: Order from slowest to fastest: $n^2, 2^n, \log n, n!, n \log n, 1$.**  
   *A:* $1 < \log n < n < n \log n < n^2 < 2^n < n!$.

---

# LECTURE 3: Divide & Conquer, Strassen's Algorithm & Master Theorem
**Lecturer:** Mr M. Mguni | **Source:** Session 4

### Slide 1: The Greedy Paradigm & The Exam Trap
- **Greedy Strategy:** Makes locally optimal choices at each step, never backtracks.
- **CRITICAL EXAM ALERT:** Dijkstra's Algorithm is a Greedy algorithm.
- **Hidden Concept (Why Dijkstra Fails on Negative Weights):** Greedy permanently marks a vertex as finalized. A negative weight can retroactively make an alternate route cheaper, violating Greedy's core assumption.

### Slide 2: Traditional Matrix Multiplication ($O(n^3)$)
- Multiplying two $2 \times 2$ matrices $C = A \times B$:
  - $c_{11} = a_{11}b_{11} + a_{12}b_{21}$
  - $c_{12} = a_{11}b_{12} + a_{12}b_{22}$
  - $c_{21} = a_{21}b_{11} + a_{22}b_{21}$
  - $c_{22} = a_{21}b_{12} + a_{22}b_{22}$
- Requires **8 scalar multiplications** and 4 additions.
- Recursive division of $n \times n$ matrix:
  $$T(n) = 8T(n/2) + O(n^2) \implies O(n^3)$$
- For $n = 1024$, $n^3 \approx 1,073,741,824$ operations!

### Slide 3: Volker Strassen's 1969 Breakthrough (8 Down to 7)
- **Computer Architecture Secret:** In CPU hardware, multiplication uses multiple clock cycles and massive silicon space, while addition is cheap (1 cycle). Strassen traded 1 multiplication for 18 additions!
- **The 7 Products:** $P, Q, R, S, T, U, V$.
- **Recombination:**
  - $c_{11} = P + S - T + V$
  - $c_{12} = R + T$
  - $c_{21} = Q + S$
  - $c_{22} = P + R - Q + U$
- **New Recurrence:**
  $$T(n) = 7T(n/2) + O(n^2) \implies O(n^{\log_2 7}) \approx O(n^{2.807})$$

### Slide 4: The Master Theorem Demystified
General Form:
$$T(n) = a \cdot T(n/b) + f(n)$$
Compare $f(n)$ with watershed boundary $n^{\log_b a}$:
- **Case 1 (Leaves Dominate):** $f(n) < n^{\log_b a} \implies T(n) = \Theta(n^{\log_b a})$. *(e.g. Strassen: $n^2 < n^{2.807}$)*
- **Case 2 (Balanced Tie):** $f(n) = \Theta(n^{\log_b a}) \implies T(n) = \Theta(n^{\log_b a} \log n)$. *(e.g. Merge Sort: $T(n) = 2T(n/2) + n \implies \Theta(n \log n)$)*
- **Case 3 (Root Dominates):** $f(n) > n^{\log_b a} \implies T(n) = \Theta(f(n))$.
- **The Crossover Trap:** Strassen is not used for $n < 64$ because the 18 additions create a high constant factor. Naive $O(n^3)$ wins on small matrices.

### Slide 5: Lecture 3 Checkup Quiz (5 Active Recall Questions)
1. **Q: Why does Dijkstra's Algorithm fail if a graph contains negative edge weights?**  
   *A:* Because it greedily finalizes shortest distances. A negative edge can retroactively make an already-visited path shorter.
2. **Q: How many scalar multiplications are in naive $2 \times 2$ matrix multiplication vs Strassen's?**  
   *A:* Naive uses 8 multiplications; Strassen reduces this to 7 multiplications.
3. **Q: What is the time complexity of Strassen's algorithm and where does it originate?**  
   *A:* $O(n^{2.807})$, from $n^{\log_2 7}$ via the Master Theorem.
4. **Q: Solve the recurrence for Merge Sort: $T(n) = 2T(n/2) + n$ using Master Theorem.**  
   *A:* $a=2, b=2 \implies n^{\log_2 2} = n^1 = n$. Since $f(n) = \Theta(n)$, this is Case 2: $T(n) = \Theta(n \log n)$.
5. **Q: Why isn't Strassen's algorithm used for very small matrices (e.g. $n = 4$)?**  
   *A:* The constant factor overhead of 18 matrix additions and memory allocations outweighs the asymptotic benefit until $n \ge 64$ to $128$.
