# Data Structures & Algorithms (DSA) Engineering Guide

All educational data structures and algorithms live in `/dsa` and are implemented manually in Python without built-in `sort()`, `sorted()`, `bisect`, `heapq`, `collections.deque`, or `dict` shortcuts.

---

## 1. Feature-to-DSA Mapping Table

| Application Feature | DSA Module & Class/Function | Where Used in Codebase | Purpose |
|---|---|---|---|
| Exact Student ID Lookup | `dsa.hash_table.HashTable` / `hash_lookup` | `student_service.py` -> `lookup_student_dsa` | Average $O(1)$ student code lookup using polynomial rolling hash |
| Sorted Student Directory | `dsa.sorting` (`bubble`, `selection`, `insertion`, `merge`, `quick`, `heap`) | `student_service.py` -> `list_students` | Sorts student records by name, code, CGPA, or enrollment date and returns step/comparison/swap metrics |
| Student Binary Search | `dsa.searching.binary_search_iterative` & `binary_search_recursive` | `student_service.py` & `dsa_lab_service.py` | $O(\log n)$ lookup over sorted student arrays |
| CGPA Range Filter | `dsa.bst.BinarySearchTree.range_query` & `AVLTree` | `student_service.py` -> `list_students` (`min_cgpa`/`max_cgpa`) | Pruned $O(k + h)$ range traversal across CGPA values |
| Top Performers Leaderboard | `dsa.heap.MaxHeap` / `top_n` | `dashboard_service.py` -> `get_dashboard_summary` | Extracts top 5 highest-CGPA students in $O(n + k \log n)$ |
| Undo Last Student Mutation | `dsa.stack.ArrayStack` | `student_service.py` -> `undo_last_student_action` | LIFO restoration of previous student state or soft-delete revert |
| CSV Batch Import Queue | `dsa.queue.LinkedQueue` | `student_service.py` -> `import_students_csv` | FIFO buffering and deterministic row-by-row validation/import |
| Prerequisite DAG Validation | `dsa.graph.AdjacencyListGraph` | `course_service.py` & `enrollment_service.py` | Cycle detection (DFS 3-color), topological semester order (Kahn's), BFS/DFS |
| Round-Robin Lab Sections | `dsa.circular_linked_list.CircularLinkedList` | `dsa_lab_service.py` | Cyclic rotation across academic sections |
| Bidirectional / Linear Lists | `SinglyLinkedList`, `DoublyLinkedList`, `DynamicArray` | `dsa_lab_service.py` & internal structures | Explicit pointer manipulation, O(1) ends, amortized dynamic resizing |

---

## 2. Time & Space Complexity Reference

| Structure / Algorithm | Best | Average | Worst | Space |
|---|---|---|---|---|
| `DynamicArray` (`append` / index) | $O(1)$ | $O(1)$ amortized | $O(n)$ resize | $O(n)$ |
| `SinglyLinkedList` (insert head / search) | $O(1)$ / $O(1)$ | $O(1)$ / $O(n)$ | $O(1)$ / $O(n)$ | $O(n)$ |
| `DoublyLinkedList` (insert/delete ends) | $O(1)$ | $O(1)$ | $O(1)$ | $O(n)$ |
| `CircularLinkedList` (`append` / `rotate`) | $O(1)$ | $O(1)$ | $O(1)$ | $O(n)$ |
| `ArrayStack` / `LinkedStack` (`push`/`pop`/`peek`) | $O(1)$ | $O(1)$ | $O(1)$ | $O(n)$ |
| `CircularArrayQueue` / `LinkedQueue` (`enqueue`/`dequeue`) | $O(1)$ | $O(1)$ | $O(1)$ | $O(n)$ |
| `HashTable` (`chaining` / `open_addressing`) | $O(1)$ | $O(1)$ | $O(n)$ | $O(n)$ |
| `BinarySearchTree` (`search`/`insert`/`delete`) | $O(1)$ | $O(\log n)$ | $O(n)$ skewed | $O(n)$ |
| `AVLTree` (`search`/`insert` with rotations) | $O(1)$ | $O(\log n)$ | $O(\log n)$ | $O(n)$ |
| `MinHeap` / `MaxHeap` (`insert`/`extract`) | $O(1)$ / $O(\log n)$ | $O(\log n)$ | $O(\log n)$ | $O(n)$ |
| `AdjacencyListGraph` (BFS / DFS / Kahn Topo) | $O(V + E)$ | $O(V + E)$ | $O(V + E)$ | $O(V + E)$ |
| `AdjacencyListGraph` (Dijkstra Shortest Path) | $O((V + E)\log V)$ | $O((V + E)\log V)$ | $O((V + E)\log V)$ | $O(V + E)$ |
| Linear Search | $O(1)$ | $O(n)$ | $O(n)$ | $O(1)$ |
| Binary Search (Iterative / Recursive) | $O(1)$ | $O(\log n)$ | $O(\log n)$ | $O(1)$ / $O(\log n)$ |
| Bubble Sort (early-exit optimized) | $O(n)$ | $O(n^2)$ | $O(n^2)$ | $O(1)$ |
| Selection Sort | $O(n^2)$ | $O(n^2)$ | $O(n^2)$ | $O(1)$ |
| Insertion Sort | $O(n)$ | $O(n^2)$ | $O(n^2)$ | $O(1)$ |
| Merge Sort | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ |
| Quick Sort (median-of-three pivot) | $O(n \log n)$ | $O(n \log n)$ | $O(n^2)$ | $O(\log n)$ |
| Heap Sort | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ |

---

## 3. Sample Input & Output

### Example 1: Hash Table Student Lookup
- **Input**: `items = [{"student_code": "CS-2024-001", "cgpa": 3.85}, ...]`, `target = "CS-2024-001"`
- **Hash Function**: Polynomial rolling hash `h = (h * 131 + ord(ch)) & 0x7FFFFFFF` modulo capacity `16` (auto-rehashes at load factor `> 0.72`).
- **Output**: `(found_student, probes=1)` -> `execution_time_ms ~ 0.02 ms`.

### Example 2: Course Prerequisite Cycle Check
- **Input**: Existing edge `CS101 -> CS201`, `CS201 -> CS301`. Admin tries adding `CS301 -> CS101`.
- **Algorithm**: `AdjacencyListGraph.has_cycle()` runs 3-color DFS (`UNVISITED`, `VISITING`, `VISITED`). Detecting an edge to a `VISITING` ancestor raises HTTP `400 Bad Request` (`Circular prerequisite detected`), rejecting the invalid edge before DB commit.
