# Tournament summary

Games: 300 | Depth-6 W-L-D: 220-12-68 | Scored decisions: 3722

The tournament is evaluation-only: logged games and hand-crafted positions are never used to train or tune the engine.

## Matchup results

| Matchup | Games | Depth-6 W | L | D | Win rate | Score rate | Avg moves | Avg game (s) | AI move avg (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| depth6_vs_random | 100 | 100 | 0 | 0 | 100.0% | 100.0% | 11.56 | 0.247 | 40.9 |
| depth6_vs_greedy | 100 | 50 | 0 | 50 | 50.0% | 75.0% | 25.50 | 0.276 | 21.2 |
| depth6_vs_depth2 | 50 | 38 | 3 | 9 | 76.0% | 85.0% | 33.06 | 0.447 | 13.5 |
| depth6_vs_depth4 | 50 | 32 | 9 | 9 | 64.0% | 73.0% | 39.44 | 0.548 | 13.9 |

Depth-6 W/L/D are from the depth-6 player's perspective. Score rate is (wins + 0.5 × draws) / games. Timing covers all logged AI moves in the matchup.

## Depth-6 results by color

| Matchup | As Red (W-L-D) | As Yellow (W-L-D) |
|---|---|---|
| depth6_vs_random | 50-0-0 | 50-0-0 |
| depth6_vs_greedy | 50-0-0 | 0-0-50 |
| depth6_vs_depth2 | 13-3-9 | 25-0-0 |
| depth6_vs_depth4 | 25-0-0 | 7-9-9 |

## Evaluation-sign agreement

Scores are from the side to move at each decision. Each scored decision is normalized against the moving player's eventual outcome (win = +1, loss = −1). Draw games are excluded from the primary rate and counted separately. A zero score counts as a disagreement.

### Search score

| Scope | Decisive decisions | Agree | Rate | Zero scores | Draw decisions excluded |
|---|---:|---:|---:|---:|---:|
| Overall | 3722 | 2722 | 73.1% | 43 | 1806 |
| depth6_vs_random | 603 | 358 | 59.4% | 1 | 0 |
| depth6_vs_greedy | 250 | 100 | 40.0% | 0 | 1050 |
| depth6_vs_depth2 | 1275 | 971 | 76.2% | 42 | 378 |
| depth6_vs_depth4 | 1594 | 1293 | 81.1% | 0 | 378 |

### Static evaluation

| Scope | Decisive decisions | Agree | Rate | Zero scores | Draw decisions excluded |
|---|---:|---:|---:|---:|---:|
| Overall | 3722 | 2599 | 69.8% | 465 | 1806 |
| depth6_vs_random | 603 | 386 | 64.0% | 129 | 0 |
| depth6_vs_greedy | 250 | 100 | 40.0% | 150 | 1050 |
| depth6_vs_depth2 | 1275 | 814 | 63.8% | 107 | 378 |
| depth6_vs_depth4 | 1594 | 1299 | 81.5% | 79 | 378 |

## Timing and search statistics by depth

| Depth | AI moves | Avg ms | Median ms | Max ms | Avg nodes | Max nodes |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 820 | 0.2 | 0.3 | 0.5 | 38.2 | 57 |
| 4 | 978 | 2.5 | 1.6 | 8.4 | 440.3 | 1471 |
| 6 | 3730 | 26.6 | 14.3 | 146.3 | 4582.9 | 25437 |

## Depth-6 timing by matchup

| Matchup | Depth-6 moves | Avg ms | Median ms | Max ms | Avg nodes | Max nodes |
|---|---:|---:|---:|---:|---:|---:|
| depth6_vs_random | 603 | 40.9 | 46.1 | 146.3 | 6842.8 | 24610 |
| depth6_vs_greedy | 1300 | 21.2 | 6.9 | 99.6 | 3586.0 | 16304 |
| depth6_vs_depth2 | 833 | 26.6 | 19.8 | 145.0 | 4682.3 | 25437 |
| depth6_vs_depth4 | 994 | 25.1 | 9.6 | 124.9 | 4432.6 | 21924 |

