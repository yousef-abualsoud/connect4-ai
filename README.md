# Connect 4 AI

University of Petra — Artificial Intelligence (606360), First Semester 2026/2027

**Authors:** Yousef Abu-Al Soud (202310168) and Omar Hirzallah (202420158)  
**Instructor:** Dr. Bassam Haddad

A Connect 4 program that plays against humans using negamax search with
alpha–beta pruning and a hand-written evaluation function. The AI does not
learn from data; logged games and hand-crafted positions are used only to
verify the engine and evaluation function.

## Status

Phase 3 implementation is in progress. Milestones are tracked as commits and
tags in this repository.

## Planned structure

- `connect4/` — game rules, search, evaluation, players, logging, and Pygame UI
- `scripts/` — position validation, tournament runner, and result summaries
- `tests/` — unit, differential, search, and UI smoke tests
- `data/` — hand-crafted positions and generated game logs
- `results/` — tournament summaries and tables
- `report/`, `slides/` — final report and presentation

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Authorship note

The project is hosted in the private repository
`yousef-abualsoud/connect4-ai`. The report and project contributors remain
Yousef Abu-Al Soud and Omar Hirzallah, as listed in Phase 2.
