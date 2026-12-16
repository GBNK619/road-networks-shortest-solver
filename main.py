import os
from heapq import heappush, heappop

INF = 1 << 62


def solve():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    stem = None
    in_path = None
    for entry in os.scandir(in_dir):
        name = entry.name
        if name.endswith(".in"):
            stem = name[:-3]
            in_path = entry.path
            break
    if in_path is None:
        raise FileNotFoundError(f"no .in file found in {in_dir!r}")

    with open(in_path, "rb") as fh:
        it = map(int, fh.read().split())
    nxt = it.__next__

    out_lines = []
    append_line = out_lines.append

    for _ in range(nxt()):
        n = nxt()
        m = nxt()
        s = nxt()

        hubs = [nxt() for _ in range(s)]

        # --- CSR construction -------------------------------------------
        # Pass 1 (while reading edges): stash endpoints/weights in flat
        # lists and count out-degree per node.
        deg = [0] * n
        src = [0] * m
        dst = [0] * m
        wgt_in = [0] * m
        for i in range(m):
            u = nxt()
            src[i] = u
            dst[i] = nxt()
            wgt_in[i] = nxt()
            deg[u] += 1

        # Prefix sums -> offsets[u]..offsets[u+1] is u's slice.
        offsets = [0] * (n + 1)
        running = 0
        for u in range(n):
            offsets[u] = running
            running += deg[u]
        offsets[n] = running

        # Pass 2: scatter edges into flat CSR arrays via a cursor copy.
        to = [0] * m
        wgt = [0] * m
        cursor = offsets[:-1]
        for i in range(m):
            u = src[i]
            p = cursor[u]
            to[p] = dst[i]
            wgt[p] = wgt_in[i]
            cursor[u] = p + 1
        del src, dst, wgt_in, deg, cursor

        # --- Multi-source Dijkstra --------------------------------------
        dist = [INF] * n
        heap = []
        push = heappush
        pop = heappop
        for hub in hubs:
            dist[hub] = 0
            push(heap, (0, hub))

        off = offsets
        while heap:
            d, u = pop(heap)
            if d != dist[u]:  # stale heap entry
                continue
            for p in range(off[u], off[u + 1]):
                nd = d + wgt[p]
                v = to[p]
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd, v))

        reachable = 0
        total = 0
        for d in dist:
            if d < INF:
                reachable += 1
                total += d
        append_line(f"{reachable} {total}")

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "w", newline="\n") as fh:
        fh.write("\n".join(out_lines))
        fh.write("\n")


if __name__ == "__main__":
    solve()
