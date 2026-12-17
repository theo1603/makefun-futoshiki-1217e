[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/theo1603/makefun-futoshiki-1217e/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/theo1603/makefun-futoshiki-1217e/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz solver

A fast Futoshiki solver in pure Python (standard library only). Each cell
keeps a bitmask of candidate values; singleton cells prune their row and
column, inequality bounds propagate through chains of empty cells (a cell
below a chain of length L is at most N − L, and so on), and row/column
hidden singles plus naked pairs prune further. Search branches on the
minimum-remaining-values cell, ties broken by inequality degree.

## How to run

Grading mode: place a batch file at `/input/<id>.in`; running
`python3 main.py` writes the solved grids to `/output/<id>.out`.

Local check: with no `/input` batch present, the program reads the batch
from stdin and writes to stdout instead:

```sh
python3 main.py < sample.txt
```

Input: line 1 is `T` (1..32). Each puzzle starts with `N K`
(4 ≤ N ≤ 8), then N lines of N integers (0 = empty), then K lines
`r1 c1 r2 c2` meaning `grid[r1][c1] < grid[r2][c2]`. Output is the solved
grid of each puzzle, N lines of space-separated integers, in input order.
