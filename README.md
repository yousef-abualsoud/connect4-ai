# Connect 4 AI

University of Petra — Artificial Intelligence (606360), First Semester 2026/2027

**Authors:** Yousef Abu-Al Soud (202310168) and Omar Hirzallah (202420158)  
**Instructor:** Dr. Bassam Haddad

A Connect 4 program that plays against humans using negamax search with
alpha–beta pruning and a hand-written evaluation function. The AI does not
learn from data; logged games and hand-crafted positions are used only to
verify the engine and evaluation function.

## Features

- Bitboard-backed 7×6 board with legal moves, make/unmake, and win/draw detection
- Negamax + alpha–beta search with move ordering: immediate win, immediate block,
  center-first, remaining moves
- 69-window evaluation function with weights +100/−120/+10/−12 and a +3 center
  bonus for zero-indexed columns 2, 3, and 4
- Difficulty levels: Easy (depth 1), Medium (depth 4), Hard (depth 6)
- Pygame interface with click-to-drop, difficulty buttons, New Game, and an AI
  thinking panel showing depth, score, nodes, timing, and root scores
- CSV logging for games and per-move decisions
- 20 hand-crafted tactical positions (immediate wins/blocks, forced two-move
  traps, and double-threat defenses)
- 300-game evaluation tournament with JSON/Markdown summary tables and
  normalized evaluation-sign agreement

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Run

Play against the AI in the Pygame window:

```bash
python main.py
```

Choose a starting difficulty with `--difficulty easy|medium|hard`.

Run the test suite:

```bash
python -m pytest -q
```

Validate the hand-crafted positions at depths 1, 4, and 6:

```bash
python scripts/validate_positions.py
```

Run the 300-game tournament and build the summary tables:

```bash
python scripts/tournament.py --overwrite
python scripts/summarize_results.py
```

## Verification results

Hand-crafted positions: depth 1 solves 11/20, depth 4 solves 20/20, and depth 6
solves 20/20.

Tournament (300 games, depth-6 perspective):

| Matchup | Games | W | L | D |
|---|---:|---:|---:|---:|
| depth-6 vs random | 100 | 100 | 0 | 0 |
| depth-6 vs greedy | 100 | 50 | 0 | 50 |
| depth-6 vs depth-2 | 50 | 38 | 3 | 9 |
| depth-6 vs depth-4 | 50 | 32 | 9 | 9 |
| **Total** | **300** | **220** | **12** | **68** |

Normalized search-score sign agreement is 73.1% over 3,722 decisive
decisions, with 1,806 decisions from drawn games excluded and reported
separately. Full tables are in `results/summary.md` and `results/summary.json`.

## Documentation

- [Final report](report/report.pdf) — source in `report/report.tex`
- [Presentation slides](slides/slides.pdf) — source in `slides/slides.tex`
- [Demo guide](docs/DEMO.md)
- [Tournament summary tables](results/summary.md)

## Project layout

- `connect4/` — board, evaluation, search, players, game runner, logging, positions, UI
- `scripts/` — position validation, screenshot capture, tournament and summary tools
- `tests/` — unit, differential, search, evaluation, position, logging, and UI tests
- `data/` — hand-crafted positions and generated game logs
- `results/` — tournament summaries and tables
- `report/` — LaTeX report, compiled PDF, and UI screenshot
- `slides/` — beamer slides and compiled PDF
- `docs/` — demo guide

## Authorship note

The project is hosted in the private repository
`yousef-abualsoud/connect4-ai`. The report and project contributors remain
Yousef Abu-Al Soud and Omar Hirzallah, as listed in Phase 2.
