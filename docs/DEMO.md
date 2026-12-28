# Demo Guide — Connect 4 AI (Phase 3)

University of Petra — Artificial Intelligence (606360), First Semester 2026/2027  
**Authors:** Yousef Abu-Al Soud (202310168) and Omar Hirzallah (202420158)  
**Instructor:** Dr. Bassam Haddad

This guide walks through a short live demo of the Phase 3 deliverable. The
engine and tournament use only the Python standard library; Pygame is needed
only for the interactive UI.

## 1. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Check the environment:

```bash
python -m pytest -q
```

Expected result: `57 passed`.

## 2. Launch the Pygame interface

```bash
python main.py
```

Useful options:

```bash
python main.py --difficulty easy
python main.py --difficulty medium   # default
python main.py --difficulty hard
python main.py --version
```

What to show in the window:

1. The 7×6 board and hover highlight; click a column to drop a red disc.
2. The AI (Yellow) replies and the **AI thinking** panel updates with depth,
   best move, score, nodes, cutoffs, search time, static evaluation, and root
   scores for every legal column.
3. Switch between **Easy (depth 1)**, **Medium (depth 4)**, and **Hard
   (depth 6)** using the difficulty buttons. The panel should show the new
   depth on the next AI move.
4. Use **New Game** to reset the board.
5. After a game finishes, inspect the new rows appended to `data/games.csv` and
   `data/decisions.csv`.

The screenshot in `report/assets/ui_screenshot.png` was captured headlessly
with:

```bash
python scripts/capture_screenshot.py
```

## 3. Validate the 20 hand-crafted positions

```bash
python scripts/validate_positions.py
```

Expected summary:

- depth 1: `11/20` correct;
- depth 4: `20/20` correct;
- depth 6: `20/20` correct.

Talking points:

- The suite mixes 6 immediate wins, 6 immediate blocks, 4 forced two-move
  traps/forks, and 4 double-threat defenses.
- The 9 positions with `min_depth` 4 fail at depth 1 and pass at depths 4 and 6.
- `data/handcrafted_positions.json` stores the setup moves, expected moves,
  category, and minimum depth for every position.

To regenerate the JSON report:

```bash
python scripts/validate_positions.py --json results/position_validation.json
```

## 4. Show the 300-game tournament results

The full tournament takes about 100 seconds and can be re-run with:

```bash
python scripts/tournament.py --overwrite
python scripts/summarize_results.py
```

The precomputed logs and tables are already committed:

- `data/games.csv` — one row per game;
- `data/decisions.csv` — one row per move with search score, static evaluation,
  nodes, and timing;
- `results/tournament_run.json` — run manifest (seed, matchups, counts);
- `results/summary.json` — structured summary;
- `results/summary.md` — tables used in the report and slides.

Headline results (depth-6 perspective):

| Matchup | Games | W | L | D |
|---|---:|---:|---:|---:|
| depth-6 vs random | 100 | 100 | 0 | 0 |
| depth-6 vs greedy | 100 | 50 | 0 | 50 |
| depth-6 vs depth-2 | 50 | 38 | 3 | 9 |
| depth-6 vs depth-4 | 50 | 32 | 9 | 9 |
| **Total** | **300** | **220** | **12** | **68** |

Talking points:

- All games start from the empty board; depth 6 alternates colors and uses
  seeded random tie-breaking (seed 2026), so the run is reproducible.
- Depth 6 beats depth 4 `32–9–9`, confirming that deeper search is stronger.
- Against greedy, depth 6 wins all 50 games as Red and draws all 50 as Yellow;
  greedy's deterministic center-first opening is hard to break when it moves
  first.
- The 300 games and 20 positions fulfill the Phase 1/2 verification-dataset
  role. They are evaluation-only and never used for training.

## 5. Explain evaluation-sign agreement

`scripts/summarize_results.py` normalizes each logged decision score against
the moving player's eventual outcome:

- win = `+1`, loss = `−1`;
- draws are excluded from the primary rate and counted separately;
- a zero score counts as a disagreement;
- scores are from the side to move, so both score and outcome are viewed from
  the mover's perspective.

Overall results:

- search-score agreement: `73.1%` (`2,722 / 3,722` decisive decisions);
- static-evaluation agreement: `69.8%` (`2,599 / 3,722`);
- `1,806` draw decisions excluded and reported separately.

The depth-6 vs greedy matchup has `40.0%` agreement on its 250 decisive
decisions. The AI's early scores are often negative while greedy's center-first
opening still looks good inside the 6-ply horizon, then the AI finds a forced
win after greedy errs. This is a horizon/calibration effect, not a training
signal.

## 6. Other verification points

- **Move ordering:** immediate win → immediate block → center-first → remaining
  in `connect4/search.py`. This is an improvement over the Phase 2
  center-first outline.
- **Center bonus:** `+3` per own disc (and `−3` per opponent disc) in
  zero-indexed columns `(2, 3, 4)`, configurable through
  `Evaluator(center_columns=...)`. This corrects the Phase 2 “four middle
  columns” wording; a 7-column board has three symmetric middle columns.
- **Rules engine:** bitboard implementation in `connect4/board.py`, verified
  differentially against a naive reference board over 200 random games.
- **Tests:** `tests/` covers rules, search, evaluation, positions, logging, UI
  smoke tests, tournament, and summary calculations.

## 7. Build the report and slides

From the repository root:

```bash
cd report && pdflatex report.tex && pdflatex report.tex && cd ..
cd slides && pdflatex slides.tex && pdflatex slides.tex && cd ..
```

Outputs: `report/report.pdf` and `slides/slides.pdf`.

## 8. Troubleshooting

- **`ModuleNotFoundError: pygame`** — activate `.venv` and install
  `requirements-dev.txt` (`pygame-ce` provides the `pygame` import).
- **No display / headless environment** — run the screenshot or tests with
  `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`. `tests/test_ui.py` and
  `scripts/capture_screenshot.py` set these automatically.
- **Tournament refuses to overwrite logs** — pass `--overwrite` to
  `scripts/tournament.py`; without it the script protects existing logs.
- **LaTeX rerun warnings** — run `pdflatex` twice so the table of contents and
  beamer outlines resolve.

## 9. Repository map

- `connect4/` — board, evaluation, search, players, game runner, logging,
  positions, UI
- `scripts/` — validation, screenshot capture, tournament, summary
- `tests/` — automated test suite
- `data/` — hand-crafted positions and generated game/decision logs
- `results/` — run manifest and summary tables
- `report/` — LaTeX report, compiled PDF, and UI screenshot
- `slides/` — beamer slides and compiled PDF
- `docs/DEMO.md` — this guide

The repository is hosted privately at
`https://github.com/yousef-abualsoud/connect4-ai`. The contributors remain
Yousef Abu-Al Soud and Omar Hirzallah, as listed in Phase 2.
