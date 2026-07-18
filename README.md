# Football Simulation Application

A football match simulation application featuring tactical analysis, player
performance tracking, and optimization algorithms (a genetic algorithm for
lineup selection, particle swarm optimization for tactics).

![Match results screen](docs/results_screen.png)

## 🚀 Features

### Core Features
- **Player Management**: Detailed player attributes (physical, technical, mental, advanced) plus optional specialist roles (Winger, Poacher, Defensive Mid, Target Man, ...) with real simulation effects
- **Tactical Settings**: Comprehensive tactical parameters (pressing, defensive line, attacking width, home advantage, etc.)
- **Match Preparation**: Training regimes and duration settings
- **Match Simulation**: Possession-based simulation with a midfield-driven possession battle, set pieces, in-match substitutions, and detailed statistics
- **Match Preview**: Formation strengths/weaknesses and opponent scouting analysis before kickoff
- **Match Timeline**: Minute-by-minute event timeline (goals, shots, set pieces, cards, injuries, substitutions) with a progressive replay mode
- **Half-time Tactics**: The simulation pauses at minute 45 with the live score so you can adjust tactics for the second half
- **Role-aware Lineups**: Formations declare specialist slots (e.g. 4-2-3-1 = double pivot + three attacking mids) filled by your designated role players
- **Match History**: Every simulated match is stored in SQLite; all-time player totals (goals, assists, shots) aggregated from real events

### Advanced Features
- **Genetic Algorithm Optimization**: Automatic lineup optimization
- **Particle Swarm Optimization**: Tactical settings optimization
- **Advanced Reporting**: Player ratings, tactical effectiveness analysis, coaching recommendations
- **Player Performance Tracking**: Individual player statistics and match ratings
- **Strength Breakdown**: See *why* a team's strength ended up where it did — player quality vs. tactics vs. preparation, not just a final number

### Reporting
- 📊 **Visual Charts**: Possession, shots, shots on target, fouls
- 🎯 **Player Performance**: Individual ratings, goals, assists, key passes
- ⚽ **Tactical Analysis**: Possession control, attacking efficiency, defensive solidity
- 💡 **Coaching Recommendations**: Actionable improvement suggestions

## 🏗️ Architecture

The codebase is layered with a strict one-way dependency rule: an inner layer
never imports from an outer one.

```
  UI  (depends on everything below)
  `-- app_qt.py + ui_qt/      PySide6/Qt
        |
        |  depends on
        v
  SUPPORTING LAYERS  (depend on engine/ + domain/, not on any UI toolkit)
  |-- persistence/    TeamStorage -- save/load team JSON, schema-validated
  |-- reporting/      AdvancedReportingSystem, match_preview -- report/preview data
  `-- config/         simulation_weights.py -- named formula constants
        |
        |  depends on
        v
  engine/  (depends on domain/ only -- zero UI dependency, directly unit-testable)
  |-- simulation.py    simulate_match, team strength, formation selection
  `-- optimization/    ga.py (lineup), pso.py (tactics)
        |
        |  depends on
        v
  domain/  (innermost layer -- zero dependencies on anything else in the project)
  `-- models.py         Player dataclass, ATTRIBUTE_RULES
```

The rule is strict and one-way: `domain/` never imports from `engine/` or the UI,
and `engine/` never imports from the UI. This is what lets `engine/` be tested
directly (see `tests/`) without ever touching a GUI toolkit.

- **`domain/`** — the innermost layer. `Player` (a dataclass) and
  `ATTRIBUTE_RULES` are the single canonical definition of what a valid player
  looks like; everything else validates through `Player.from_raw_dict(...)`.
  Zero dependencies on anything else in the project.
- **`engine/`** — pure simulation logic (`simulate_match`, team strength,
  formation selection) and the GA/PSO optimizers. Depends only on `domain/`.
  No UI dependency at all — it's directly unit-testable.
- **`persistence/`, `reporting/`, `config/`** — supporting layers that depend on
  `domain/`/`engine/` but not on any UI toolkit.
- **`app_qt.py` + `ui_qt/`** — the UI (PySide6/Qt). The project originally also
  shipped a Tkinter UI (`app.py`); it was retired once the Qt UI reached full
  feature parity — see `update-checklist.md` for the migration history.

## 📋 Requirements

- **Python**: 3.9+
- **OS**: Windows, macOS, or Linux
- Libraries: `numpy`, `matplotlib`, `PySide6` (see `requirements.txt`)

## 🛠️ Installation

### Method 1: Automatic Installation

```bash
python install_libraries.py
python app_qt.py
```

### Method 2: Manual Installation

```bash
pip install -r requirements.txt
python app_qt.py
```

### Method 3: Using Conda

```bash
conda install numpy matplotlib
pip install PySide6
python app_qt.py
```

### Method 4: Debian/Ubuntu

```bash
pip3 install --break-system-packages numpy matplotlib PySide6
python3 app_qt.py
```

## 🧪 Testing

```bash
pip install pytest
pytest
```

## 📦 Building a Standalone Executable

See [`packaging/README.md`](packaging/README.md) — bundles `app_qt.py` with
PyInstaller into a folder that runs without a separate Python install.

## 🎮 How to Use

### 1. Team Setup
- Enter Team 1 and Team 2 (15 player tabs each; 11+ filled in is enough)
- Set tactical settings (pressing, defensive line, attacking width, etc.)
- Set match preparation (training regime, intensity, chemistry, morale)

### 2. Match Preview
Before the match runs, review both squads' formation, strengths/weaknesses,
strength breakdown, and a scouting analysis of the opponent.

![Match preview screen](docs/preview_screen.png)

### 3. Match Simulation
- Run the simulation to see the final score, stats, and advice log
- Optimize the lineup and tactics together with **Full Optimization (GA+PSO)**
- Compare the before/after result

### 4. Analysis
- Player performance table (ratings, goals, assists, key passes)
- Tactical analysis (possession control, attacking efficiency, defensive solidity)
- Coaching recommendations

## 🧠 Algorithm Details

### Formation Selection — `intelligent_formation_choice(players)`
Automatically picks the best formation for a team based on player positions and their average scores. It counts and averages the scores of defenders, midfielders, and forwards, calculates the ratio of each position group, then uses a series of rules to pick a formation (e.g. 4-3-3, 5-3-2, 4-2-3-1) based on which group is strongest and how the squad is distributed. Falls back to 4-4-2 or 4-3-2-1 if no rule matches.

### Lineup Optimization — `run_ga` (Genetic Algorithm)
Finds the best 11-player lineup from the squad to maximize match performance.
- **Population**: each individual is a list of 11 unique player indices (a lineup).
- **Fitness**: each lineup is scored by simulating several matches (averaged, to cut single-match luck out of the ranking) — goal difference, possession, shots on target, and fouls. Simulations run on copies of the players, so optimization never leaks fatigue/cards into the real squad.
- **Selection**: roulette wheel selection based on fitness.
- **Crossover**: two-point crossover with a repair step to guarantee 11 unique players.
- **Mutation**: swaps or replaces a player in the lineup with another from the squad.
- **Evolution**: repeats for a set number of generations, always keeping the best lineup found.

### Tactics Optimization — `run_pso` (Particle Swarm Optimization)
Finds the best tactical settings for a team.
- **Particles**: each particle holds a set of tactical parameters (pressing, width, style, etc.).
- **Fitness**: same simulation-based scoring as the GA (goal difference, possession, shots on target, fouls).
- **Update**: each particle moves toward its own best-known position and the swarm's global best.
- **Mutation**: if the swarm stagnates, random perturbations are applied to escape local optima.

### Match Simulation — `simulate_match`
Simulates a match between two teams using their lineups and tactics. Calculates team strengths from player attributes, formation, tactics, and preparation (plus a home-advantage bonus when a team is marked as playing at home), then simulates 100 possessions with probabilistic events for build-up, shots, goals, fouls, set pieces, cards, injuries, and fatigue accumulation. Possession is decided by a Hattrick-style **midfield battle**: the two sides' fit midfielders' ratings (recomputed every possession, so fatigue, red cards, and substitutions shift it) — not the whole-team average. A shot's goal probability factors in the opposing goalkeeper's attributes specifically. A fraction of fouls concede a **set piece**: the fouled team's best crosser delivers for its best header, against the defending keeper. Tactical advice (minutes 15–75) and substitutions (from minute 60, when a bench is provided) happen *during* the possession loop, so a substitution genuinely changes who plays the rest of the match and team strength is recalculated after a swap. Every shot and set piece (with the real shooter and build-up player), red card, and injury is recorded in a structured event timeline (`match_stats['events']`), which the reporting layer uses to credit goals, assists, and key passes to the actual players involved. Returns the final score, a chronological advice log, and match stats.

### Player Scoring — `get_player_overall_score(player)`
A single overall score per player, as a weighted sum (weights live in `config/simulation_weights.py`):
- Physical (25%): speed, stamina, strength, agility
- Technical (30%): shooting, passing, dribbling, ball control, defense, tackling
- Mental (25%): vision, decision making, leadership, composure
- Advanced (20%): work rate, temperament, crossing, heading, positioning sense, aggression

Fitness, form, and fatigue (which now accumulates during the match) are then applied as modifiers on top of the weighted score.

### Substitution Logic — `make_substitution`
Decides which player to bring in/out based on the score *as it stands at that minute* and both teams' tactics: if losing, favors more attacking options; if winning, favors more defensive ones; if drawing, adjusts based on tactical context. Runs inside the match at minutes 60 and 75; when a real bench is supplied, the swap changes who's playing for the remaining possessions and both teams' strengths are recomputed.

## 📁 File Structure

```
football-team-match-final/
├── app_qt.py               # Entry point (PySide6/Qt UI)
├── install_libraries.py    # Installation helper script
├── requirements.txt        # Python dependencies
├── domain/                 # Innermost layer: Player dataclass, ATTRIBUTE_RULES
│   └── models.py
├── engine/                 # Pure simulation logic, no UI dependency
│   ├── simulation.py       # simulate_match, team strength, formations
│   └── optimization/
│       ├── ga.py           # Genetic algorithm (lineup optimization)
│       └── pso.py          # Particle swarm optimization (tactics)
├── persistence/
│   ├── team_storage.py     # Save/load team JSON files, schema-validated
│   └── match_history.py    # SQLite match history + cross-match player totals
├── reporting/
│   ├── advanced_reporting.py  # Player ratings, tactical analysis, recommendations
│   └── match_preview.py       # Pre-match formation/opponent-analysis data
├── config/
│   └── simulation_weights.py  # Named formula weight constants
├── ui_qt/                  # Qt UI screens/widgets
│   ├── main_window.py, team_input_screen.py, preview_screen.py,
│   │   results_screen.py, field_widget.py, formation_layout.py,
│   │   timeline_widget.py, history_dialog.py, half_time_dialog.py,
│   │   player_form.py, searchable_list_dialog.py, theme.py, workers.py
├── packaging/
│   ├── app_qt.spec          # PyInstaller build spec
│   └── README.md            # Build instructions
├── tests/                  # pytest suite
├── team_data/               # Example saved teams (JSON)
├── docs/                   # Screenshots used in this README
├── update-checklist.md     # Refactor/architecture history and status
└── upgrade-roadmap.md      # Competitive-comparison upgrade checklist (vs FM/Hattrick/Top Eleven)
```

## 🔧 Troubleshooting

### Common Issues

1. **"No module named 'numpy'"** — `pip install numpy`
2. **"No module named 'matplotlib'"** — `pip install matplotlib`
3. **"No module named 'PySide6'"** — `pip install PySide6`
4. **"No module named 'pip'"** — `python -m ensurepip --upgrade`
5. **Charts not displaying** — the application falls back to text-based statistics if matplotlib isn't available; install it for visual charts

### Getting Help

1. Check that Python 3.9+ is installed
2. Ensure all required libraries are installed (`pip install -r requirements.txt`)
3. Run the installation script: `python install_libraries.py`
4. Check the console for error messages

## 🎯 Target Users

- **Local Coaches**: easy-to-use interface (English)
- **Football Teams**: comprehensive player and tactical management
- **Coaching Education**: learning tool for tactical understanding
- **Match Analysis**: professional-level reporting and insights

## 🚀 Future Enhancements

- **Season/League Mode**: Multi-match seasons with player development driven by the existing `potential`/`experience`/`age` attributes
- **Pitch Zones**: Hattrick-style per-sector ratings (defense/midfield/attack) shown after the match
- **Match Context**: Competition type, weather
- **Export Reports**: PDF/Excel export functionality

## 📞 Support

For technical support or feature requests, please contact the development team.

---

**License**: Educational Use
