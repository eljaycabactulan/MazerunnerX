# MazeRunner X

A Python + Pygame maze game focused on **pathfinding, terrain costs, and algorithm visualization**. Play through multiple modes (Explore, Dynamic, Multi-Goal, AI Duel, Level) and compare how different algorithms search the maze.

## Setup (Windows)

### 1) Create/activate a virtual environment (recommended)

```powershell
cd C:\Users\user\Documents\CSC108\MazeRunner
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

This project uses `pygame-ce` (community edition of Pygame).

```powershell
python -m pip install --upgrade pip
python -m pip install pygame-ce
```

### 3) Run the game

```powershell
python .\mazerunner_x.py
```

You’ll land in the in-game menu to choose a mode.

## Game Mechanics

### Terrain and cost
Each move has a cost based on the tile you step onto:

- **Grass**: cost **1**
- **Water**: cost **3**
- **Mud**: cost **5**
- **Lava**: **impassable**

Your **Total Cost** increases as you move.

### Energy Fuel (optional)
Some modes support an optional **Energy Fuel** constraint (toggle with **E** when available). When enabled:

- Energy decreases by the **terrain cost per move** (same numbers as above)
- If you don’t have enough energy to pay for a move, the move is blocked
- If energy reaches 0, you lose

**Level Mode max energy** (when enabled):
- Easy: **75**
- Medium: **100**
- Hard: **125**

### Path / algorithm visualization
- **SPACE** computes a path using the currently selected algorithm
- **V** toggles path display
- **A** cycles algorithms (varies by mode)

The side panel shows algorithm stats (e.g., time in ms) when available.

## Game Modes

- **Explore**: Core maze navigation and pathfinding visualization.
- **Dynamic**: The maze changes during play (walls/obstacles shift), forcing adaptation.
- **Multi-Goal**: Collect multiple checkpoints (tokens) before reaching the final goal.
- **AI Duel**: Race an AI to the goal. Includes variants (e.g., “blind” duel).
- **Level**: Progressive difficulty:
  - **Level 1 (Easy)**: 25×25
  - **Level 2 (Medium)**: 30×30
  - **Level 3 (Hard)**: 35×35 + dynamic terrain/wall shifting

## Algorithms Used

The game supports these pathfinding algorithms:

- **Dijkstra** (uniform-cost search)
- **A\*** with **Manhattan heuristic**
- **A\*** with **Euclidean heuristic**
- **Bidirectional A\***
- **Multi-Goal search** (used for checkpoint routing)

## Controls (common)

Controls are also shown in the in-game side panel. Common keys include:

- **Arrow keys**: Move
- **Mouse**: Click-to-move (when supported)
- **SPACE**: Compute path
- **V**: Toggle path
- **A**: Change algorithm
- **H**: Hint
- **ESC**: Pause
- **F11**: Fullscreen
- **P**: Music
- **E**: Toggle Energy Fuel (only in modes that support it)

## Benchmarking (Level Mode algorithms)

A small script is included to benchmark algorithms on Level Mode mazes:

```powershell
python .\benchmark_level_algorithms.py --trials 25
```

What it reports per level:
- Average algorithm compute time (ms)
- Average nodes explored

Notes:
- Each trial generates a new maze and runs all algorithms on that same maze.
- This benchmarks algorithm compute time, not rendering.

## Build an EXE (PyInstaller)

A PyInstaller spec file is included:

```powershell
python -m pip install pyinstaller
pyinstaller .\MazeRunnerX.spec
```

Build outputs typically land in `dist/`.

## Project Structure

- `mazerunner_x.py`: Main game loop, maze generation, pathfinding algorithms, rendering
- `modes/`: Mode-specific side panel layouts
- `utils/`: UI helpers (buttons, homescreen, etc.)
- `assets/`: Images, fonts, music, sound effects
- `tools/`: Small helper scripts (e.g., SFX generation)

## Libraries / Tools Used

- **Python**
- **pygame-ce** (graphics/input/audio)
- **PyInstaller** (optional packaging via `MazeRunnerX.spec`)


