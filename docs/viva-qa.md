# BSCS DSA Project — 20 Viva Questions & Answers

1. **Where are data structures actually used in SRMS rather than as demo code?**
   `HashTable` powers exact student ID lookup, `BST.range_query` filters CGPA ranges, `MaxHeap` ranks the top 5 performers on the dashboard, `ArrayStack` powers mutation undo, `LinkedQueue` processes FIFO CSV import batches, `AdjacencyListGraph` validates course prerequisite DAGs, and custom sorting algorithms power DSA-sorted directory queries.

2. **Why did you implement `DynamicArray` without simply relying on Python `list.append` everywhere?**
   To explicitly demonstrate contiguous buffer reallocation, capacity doubling (`2x`), shrinking when utilization drops below 25%, bounds checking, and amortized $O(1)$ insertion analysis.

3. **How does your `HashTable` avoid collisions and handle growth?**
   It uses a deterministic polynomial rolling hash (`base 131`) over string keys and supports both **separate chaining** (bucket lists) and **open addressing** (linear probing with `_TOMBSTONE` markers). When load factor exceeds `0.72`, `_rehash(capacity * 2)` redistributes entries.

4. **Why do you need tombstones in open-addressing hash tables?**
   Setting a deleted slot to `None` would break the probe chain for keys inserted after a collision. A `_TOMBSTONE` sentinel lets searches continue probing while allowing future insertions to reuse the slot.

5. **How does your BST handle duplicate CGPA keys (e.g., two students both with 3.75)?**
   Each `BSTNode` stores a `records: list[T]` bucket for its key rather than overwriting or rejecting duplicates, preserving all tied students during `inorder` and `range_query` traversals.

6. **What is the difference between `BinarySearchTree` and `AVLTree` in your project?**
   `BinarySearchTree` can degrade to height $O(n)$ on sorted input; `AVLTree` tracks node heights and performs LL, RR, LR, and RL rotations whenever `|balance_factor| > 1`, guaranteeing $O(\log n)$ height.

7. **How does `range_query(low, high)` achieve $O(k + h)$ complexity instead of scanning all $n$ nodes?**
   It prunes subtrees: it only descends `left` when `low < node.key` and only descends `right` when `node.key < high`, visiting only $k$ matching nodes plus the boundary path of length $O(h)$.

8. **Why use a `MaxHeap` (`top_n`) for the dashboard's Top 5 Students instead of sorting all records?**
   Building the heap takes $O(n)$ via bottom-up `heapify`, and extracting the top $k=5$ elements takes $O(k \log n)$, which is faster than sorting the entire collection when $k \ll n$.

9. **How is the course prerequisite cycle check implemented?**
   `AdjacencyListGraph.has_cycle()` performs 3-state DFS (`0 = unvisited`, `1 = visiting/on-stack`, `2 = visited`). Encountering a neighbor in state `1` proves a back-edge (cycle) in $O(V + E)$ time.

10. **Which algorithm computes valid semester-by-semester course ordering?**
    Kahn's topological sort (`AdjacencyListGraph.topological_sort()`), using manual in-degree counting and our `LinkedQueue` to emit courses whose prerequisites have all been satisfied.

11. **Why is Quick Sort implemented with median-of-three pivot selection?**
    Choosing the median of `(low, mid, high)` prevents $O(n^2)$ worst-case behavior on already-sorted or reverse-sorted student lists, which occur frequently in academic directories.

12. **Which sorting algorithms in your `dsa/sorting.py` module are stable?**
    Bubble Sort, Insertion Sort, and Merge Sort are stable (preserving relative order of equal keys), whereas Selection Sort, Quick Sort, and Heap Sort are not.

13. **What is the space complexity difference between Iterative and Recursive Binary Search?**
    Iterative Binary Search runs in $O(1)$ auxiliary space, while Recursive Binary Search uses $O(\log n)$ call-stack frames.

14. **Why do you pass `NullPool` and `statement_cache_size=0` in SQLAlchemy?**
    Vercel serverless functions spin up ephemeral instances and connect through Supabase's `pgbouncer` transaction pooler, which does not support persistent client-side prepared statements or pooled idle connections across frozen Lambdas.

15. **How does your Undo feature work across stateless serverless requests?**
    Each mutation pushes a pre-change JSON snapshot onto a logical stack (`ArrayStack` model) backed by the `undo_actions` PostgreSQL table so popping the last action works reliably across Vercel cold starts.

16. **How is Role-Based Access Control (RBAC) enforced securely?**
    Every FastAPI route declares `Depends(require_permission("..."))`. Permissions are evaluated on the backend from the database-backed user role, and Teachers are additionally filtered by their assigned `user_departments` IDs.

17. **How are passwords and reset tokens protected?**
    Passwords use Argon2id (`argon2-cffi`). Password reset tokens are generated with `secrets.token_urlsafe`, hashed with SHA-256 before database storage, single-use, and expire after 30 minutes.

18. **Why store JWTs in `httpOnly`, `SameSite` cookies instead of `localStorage`?**
    `httpOnly` cookies cannot be read by JavaScript, protecting session credentials against XSS token theft, while `SameSite` mitigates CSRF.

19. **How do you keep the initial frontend JavaScript bundle under 200 KB gzipped?**
    All routes, Recharts visualizations (`DashboardPage`), and the `DsaLabPage` are code-split via `React.lazy` + `Suspense`, and Rollup/Rolldown separates `charts-vendor` into an async chunk (~143 KB gzip) not downloaded on initial login load (~150 KB gzip total).

20. **How does the PWA behave when the user goes offline?**
    The Workbox service worker precaches the Vite app shell (`dist/index.html`, JS, CSS, icons) and serves the cached shell offline while displaying an accessible `OnlineIndicator` banner warning the user to reconnect before mutating database records.
