# Strategy — road-networks-shortest-solver

## Problem shape

Up to 32 maps per input file; each map has N ≤ 5000 nodes, M ≤ 25000 directed
roads with weights 0..1,000,000, and S ≤ 10 hub (source) nodes. For every map
we output the number of nodes reachable from any hub and the sum of their
shortest distances (hubs count as reachable at distance 0). Total hidden roads
are roughly 30k–80k and the whole run — interpreter startup included — must
finish inside 0.75 seconds, so the design is dominated by constant factors:
fast parsing, flat arrays, and a tight Dijkstra loop. Python 3.13 standard
library only; the program runs as `python3 -P -s main.py` from a working
directory outside the repo, so it touches nothing relative to cwd.

## I/O contract

- Input: the single `<id>.in` file in `MAKEFUN_INPUT_DIR` (fallback `/input`).
  A guard raises `FileNotFoundError` if no `.in` file is present.
- Output: `<id>.out` (same stem) in `MAKEFUN_OUTPUT_DIR` (fallback `/output`),
  created with `os.makedirs(..., exist_ok=True)` if needed.
- One line per map: `<reachable_count> <sum_of_shortest_distances>`, plain
  decimal, single space, LF line endings, no extra blank lines.

## Fast parse

The whole file is read as bytes and tokenised once with `data.split()`, then
consumed through a lazy `map(int, ...)` iterator bound to a local `nxt`
(`it.__next__`). This avoids building a giant intermediate list of ints up
front and avoids per-line string handling; integers are materialised exactly
once, in order, as the graph builder asks for them. Imports are kept to `os`
and `heapq` (`heappush`/`heappop` imported by name) to minimise startup cost,
and no builtin names are shadowed.

## CSR adjacency

Instead of a list of per-node lists of `(v, w)` tuples (an object per edge),
the graph is stored in Compressed Sparse Row form as flat Python lists:

1. While edges stream in from the parser, endpoints and weights go into flat
   `src`/`dst`/`wgt_in` lists and `deg[u]` counts out-degree per node.
2. A prefix sum over `deg` produces `offsets`, where node `u`'s roads occupy
   the slice `offsets[u]:offsets[u+1]`.
3. A cursor copy of `offsets` scatters each edge into the final flat `to[]`
   and `wgt[]` arrays; the temporary lists are then dropped.

Self-loops and multi-edges need no special handling — they are ordinary CSR
entries and Dijkstra naturally ignores the worse parallel edge. Flat lists
keep the hot loop free of tuple unpacking and per-node list indirection.

## Multi-source Dijkstra

All hubs are seeded into one heap at distance 0 (equivalent to a virtual
super-source with zero-weight edges), so a single Dijkstra pass yields, for
every node, the distance to its nearest hub. Details that matter for speed
and correctness:

- `dist` is a flat list of ints with a large sentinel (`INF = 1 << 62`) for
  unreached nodes; the maximum real distance (≤ 4999 × 10^6) is far below it.
- `heappush`/`heappop` and `offsets` are bound to locals (`push`, `pop`,
  `off`) before the loop.
- Stale heap entries are skipped with `if d != dist[u]: continue` instead of
  a visited set — cheaper and correct with lazy deletion.
- Zero-weight roads are fine: Dijkstra only requires non-negative weights,
  and the stale-entry check uses exact distance equality, so zero-weight
  relaxations that tie an existing distance never push duplicate work
  (`nd < dist[v]` is strict).
- Reachable count and distance sum are computed in one final pass over
  `dist`, counting entries below `INF`.

Complexity per map is O((N + M) log N) time and O(N + M) memory, with small
constants throughout — comfortably inside the budget at the stated sizes.
