# Graph Colouring Solver (Group 22, Project 08)

A Streamlit application that colours graphs with three algorithms written by the team:

- **Backtracking (BT):** exact search. Finds the minimum number of colours, or tests a fixed colour target k.
- **Genetic Algorithm (GA):** population search with selection, single-point crossover and mutation.
- **Memetic Algorithm (MA):** the GA with hill-climbing repair before each candidate is scored.

The GUI lets you enter or upload a graph, choose an algorithm and its settings, watch the search, view the coloured graph, compare runs side by side and export the results.

Module 26CSCI05I Logic and Artificial Intelligence, Fall 2026.

## Requirements

- Python 3.10 or newer
- The library in `requirements.txt` (Streamlit 1.68.0, which also installs Altair, pandas and NumPy)

## Installation

Open a terminal in this folder (the one containing `src/` and `requirements.txt`).

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the application

From the same folder, with the virtual environment active:

```bash
streamlit run src/main.py
```

Streamlit opens the app in your browser at http://localhost:8501. Press Ctrl+C in the terminal to stop it.

See `UserManual.pdf` for how to use every feature of the GUI.

## Command-line Backtracking (optional)

The exact solver can also be run without the GUI. It prints the result as JSON.

```bash
python -m src.cli --file data/example.col              # find the minimum number of colours
python -m src.cli --file data/myciel3.col --k 4        # test a fixed colour target
python -m src.cli --vertices 4 --edges "1 2;2 3;3 1;3 4"
```

Options: `--seconds` (time limit, default 30), `--max-calls` (recursive call limit), `--base` (0 or 1, the first vertex number for manual input).

## Running the tests

```bash
python -m unittest discover -s tests
```

## Datasets

The benchmark graphs are in `data/` in DIMACS `.col` format. Their sources are listed in `data/sources.json`.

| File | Vertices | Edges | Source |
|---|---|---|---|
| example.col | 4 | 4 | Made by the team |
| myciel3.col | 11 | 20 | CMU Graph Coloring Instances |
| myciel4.col | 23 | 71 | CMU Graph Coloring Instances |
| queen5_5.col | 25 | 160 | CMU Graph Coloring Instances |
| DSJC125.1.col | 125 | 736 | DIMACS benchmark (CMU COLOR04 copy) |
| DSJC250.5.col | 250 | 15,668 | DIMACS benchmark (CMU COLOR04 copy) |

Uploaded files must be UTF-8 text of at most 8 MiB, with at most 800 vertices.

## Project structure

```
src/
  main.py            Streamlit entry point
  cli.py             Command-line Backtracking runner
  models.py          Graph, settings and result data structures
  graph_io.py        Reading and saving graphs, counting conflicts
  backtracking.py    Backtracking solver
  genetic.py         Genetic Algorithm and the shared evolutionary loop
  memetic.py         Memetic Algorithm
  local_search.py    Hill-climbing repair used by the MA
  experiments.py     Grouping runs for the algorithm comparison
  reporting.py       Success rule, run summaries, JSON and CSV export
  gui/               Streamlit interface (input, settings, graph view, results, themes)
data/                Benchmark graphs in DIMACS format
tests/               Unit tests
requirements.txt     Required Python library
UserManual.pdf       How to use the GUI
```

## Team

| Member | Student ID |
|---|---|
| Omar Ahmed Mashal (team leader) | 260680 |
| Nada Hatem | 256484 |
| Eyad Marii | 260727 |
| Hasnaa Ahmed | 260759 |
| Ziad Mostafa | 257403 |
