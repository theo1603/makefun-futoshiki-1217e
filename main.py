"""Futoshiki solver: bitmask candidates, inequality bound propagation, MRV search.

Grading: the single batch file in /input/<id>.in is solved into
/output/<id>.out.  When /input holds no .in file (local sample check),
the batch is read from stdin and written to stdout instead.
"""

import sys
from os import listdir, makedirs
from os.path import isdir, join

# For every candidate mask (values 1..8 as bits 0..7): the mask of values
# strictly above its minimum, and strictly below its maximum.
_ABOVE_MIN = [~((1 << ((m & -m).bit_length())) - 1) if m else 0 for m in range(256)]
_BELOW_MAX = [(1 << (m.bit_length() - 1)) - 1 if m else 0 for m in range(256)]

_PEERS = {}
_UNITS = {}


def _peers(n):
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            row = [r * n + cc for cc in range(n)]
            for c in range(n):
                peers.append(tuple(
                    [x for x in row if x != r * n + c]
                    + [rr * n + c for rr in range(n) if rr != r]))
        _PEERS[n] = peers
    return peers


def _units(n):
    units = _UNITS.get(n)
    if units is None:
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        _UNITS[n] = units
    return units


def _unit_rules(cand, units, n):
    """Row/column rules: hidden singles and naked pairs.

    A value that fits in only one cell of a unit is assigned there; two
    cells sharing the same two candidates claim those values, which are
    removed from the unit's other cells.  Returns the changed cells, []
    if none, or None on contradiction (a value fits nowhere in a unit,
    or three cells share the same two candidates)."""
    changed = []
    full = (1 << n) - 1
    last = [0] * n
    for unit in units:
        seen = 0
        twice = 0
        pairs = {}
        for i in unit:
            m = cand[i]
            twice |= seen & m
            seen |= m
            if m.bit_count() == 2:
                pairs[m] = pairs.get(m, 0) + 1
            while m:
                bit = m & -m
                m ^= bit
                last[bit.bit_length() - 1] = i
        if seen != full:
            return None
        singles = seen & ~twice
        while singles:
            bit = singles & -singles
            singles ^= bit
            i = last[bit.bit_length() - 1]
            if not cand[i] & bit:
                return None  # cell already forced to another value
            if cand[i] != bit:
                cand[i] = bit
                changed.append(i)
        for mask, cnt in pairs.items():
            if cnt > 2:
                return None
            if cnt != 2:
                continue
            for i in unit:
                m = cand[i]
                if m != mask and m & mask:
                    nm = m & ~mask
                    if nm == 0:
                        return None
                    cand[i] = nm
                    changed.append(i)
    return changed


def _propagate(cand, peers, greater_of, less_of, stack, in_stack):
    """Shrink candidate masks in place; return False on contradiction.

    Singleton cells remove their value from row/column peers.  For every
    inequality a < b, a keeps only values below max(b) and b keeps only
    values above min(a); because changed cells are re-queued, these bounds
    travel through chains of still-empty cells.
    """
    for c in stack:
        in_stack[c] = 1
    above = _ABOVE_MIN
    below = _BELOW_MAX
    while stack:
        c = stack.pop()
        in_stack[c] = 0
        m = cand[c]
        if m == 0:
            return False
        if m & (m - 1) == 0:  # singleton: peers cannot use this value
            nm = ~m
            for p in peers[c]:
                pm = cand[p]
                if pm & m:
                    pm &= nm
                    if pm == 0:
                        return False
                    cand[p] = pm
                    if not in_stack[p]:
                        in_stack[p] = 1
                        stack.append(p)
        keep = above[m]  # c is smaller side: greater cells exceed min(c)
        for g in greater_of[c]:
            gm = cand[g] & keep
            if gm != cand[g]:
                if gm == 0:
                    return False
                cand[g] = gm
                if not in_stack[g]:
                    in_stack[g] = 1
                    stack.append(g)
        keep = below[m]  # c is greater side: smaller cells stay below max(c)
        for s in less_of[c]:
            sm = cand[s] & keep
            if sm != cand[s]:
                if sm == 0:
                    return False
                cand[s] = sm
                if not in_stack[s]:
                    in_stack[s] = 1
                    stack.append(s)
    return True


def _search(cand, peers, units, n, greater_of, less_of, degree, stack):
    in_stack = bytearray(len(cand))
    while True:
        if not _propagate(cand, peers, greater_of, less_of, stack, in_stack):
            return None
        stack = _unit_rules(cand, units, n)
        if stack is None:
            return None
        if not stack:
            break
    # Minimum-remaining-values cell choice, ties broken by inequality degree.
    best = -1
    best_mask = 0
    best_count = 99
    best_degree = -1
    for i, m in enumerate(cand):
        if m & (m - 1):
            cnt = m.bit_count()
            if cnt < best_count or (cnt == best_count and degree[i] > best_degree):
                best_count = cnt
                best_degree = degree[i]
                best = i
                best_mask = m
    if best < 0:
        return cand
    m = best_mask
    while m:
        bit = m & -m
        m ^= bit
        trial = cand[:]
        trial[best] = bit
        solved = _search(trial, peers, units, n, greater_of, less_of, degree, [best])
        if solved is not None:
            return solved
    return None


def solve_puzzle(n, givens, ineqs):
    """givens: flat list of n*n ints (0 = empty); ineqs: (smaller, greater)
    flat cell index pairs.  Returns the flat solved grid."""
    cells = n * n
    peers = _peers(n)
    greater_of = [[] for _ in range(cells)]
    less_of = [[] for _ in range(cells)]
    degree = [0] * cells
    for a, b in ineqs:
        greater_of[a].append(b)
        less_of[b].append(a)
        degree[a] += 1
        degree[b] += 1
    # Longest inequality chain into / out of each cell bounds its value:
    # a cell below a chain of length L is at most n - L, and so on.
    # (Repeated relaxation; chains are short and cells <= 64.)
    depth_in = [0] * cells
    depth_out = [0] * cells
    for _ in range(cells):
        changed = False
        for a, b in ineqs:
            if depth_in[b] < depth_in[a] + 1:
                depth_in[b] = depth_in[a] + 1
                changed = True
            if depth_out[a] < depth_out[b] + 1:
                depth_out[a] = depth_out[b] + 1
                changed = True
        if not changed:
            break
    full = (1 << n) - 1
    cand = []
    for i in range(cells):
        g = givens[i]
        if g:
            cand.append(1 << (g - 1))
        else:
            lo = depth_in[i]          # values <= lo are impossible
            hi = n - depth_out[i]     # values > hi are impossible
            cand.append(full & ~((1 << lo) - 1) & ((1 << hi) - 1))
    solved = _search(cand, peers, _units(n), n, greater_of, less_of,
                     degree, list(range(cells)))
    return [m.bit_length() for m in solved]


def solve_batch(data):
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    out = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        grid = solve_puzzle(n, givens, ineqs)
        for r in range(n):
            out.append(' '.join(map(str, grid[r * n:(r + 1) * n])))
    return ('\n'.join(out) + '\n').encode()


def main():
    names = []
    if isdir('/input'):
        names = [f for f in listdir('/input') if f.endswith('.in')]
    if names:
        makedirs('/output', exist_ok=True)
        for name in names:
            with open(join('/input', name), 'rb') as fh:
                data = fh.read()
            with open(join('/output', name[:-3] + '.out'), 'wb') as fh:
                fh.write(solve_batch(data))
    else:
        data = sys.stdin.buffer.read()
        if data.split():
            sys.stdout.buffer.write(solve_batch(data))


if __name__ == '__main__':
    main()
