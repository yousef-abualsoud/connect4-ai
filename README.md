# Connect 4 AI

University of Petra — Artificial Intelligence (606360), First Semester 2026/2027

**Authors:** Yousef Abu-Al Soud (202310168) and Omar Hirzallah (202420158)  
**Instructor:** Dr. Bassam Haddad

A Connect 4 program that plays against humans using negamax search with
alpha–beta pruning and a hand-written evaluation function. The AI does not
learn from data; logged games and hand-crafted positions are used only to
verify the engine and evaluation function.

## Implemented so far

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

## Project layout

- `connect4/` — board, evaluation, search, players, game runner, logging, positions, UI
- `scripts/` — position validation, screenshot capture, tournament and summary tools
- `tests/` — unit, differential, search, evaluation, position, logging, and UI tests
- `data/` — hand-crafted positions and generated game logs
- `results/` — tournament summaries and tables
- `report/`, `slides/` — final report and presentation

## Authorship note

The project is hosted in the private repository
`yousef-abualsoud/connect4-ai`. The report and project contributors remain
Yousef Abu-Al Soud and Omar Hirzallah, as listed in Phase 2.
