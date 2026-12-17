<img src="assets/icon.png" width="96" alt="Phase Board icon">

# Phase Board widget

A **macOS desktop widget** that shows, for each of your projects, **which phase it is in** and **the next step**.
It reads the files you **already write** (`PHASE_<N>.md`, `HANDOFF.md`, `PROGRESS.md`), so there is nothing extra to keep up to date.
GitHub dark theme, sits next to **Repo Radar** and **Contest Clock**. **No Claude** at runtime.

## How it works (the noticeboard picture)

- **Reporter** = `backend/phases.py`: walks every repo in `~/Shrinkhal-Github` → saves **`~/.phase-board/board.json`**
- **Noticeboard** = Übersicht widget: redraws every **10 min**
- Your **3 focus projects** are **pinned on top** → because they are the upskilling plan:
  **ForgeLens** (flagship) · **2026-hybrid-nodule-v2** (paper) · **improving-kldet-tiny-object-detection** (edge CV)

## Where the phase and next step come from

| File | Phase | Next step |
|---|---|---|
| `PHASE_<N>.md` or `README-phase3.md` | highest number across matching phase documents | For a templated document, a filled “Prediction vs result” means “Start Phase N+1”; otherwise use the first empty section when there is one |
| `PHASE_<N>_decisions.md` next to it | — | lets the widget skip an empty “Decisions” section |
| `docs/PROGRESS.md` | only if no phase document matched: first unfinished phase, or last listed phase if all are complete | the phase name, or “Start Phase N+1” if all are complete |
| `HANDOFF.md` | does not change the phase number | Applied last. “## Resume here” supplies resume text and replaces the next step when it contains one |

Repos with none of these are hidden unless pinned (`python3 backend/phases.py --all --print` lists them too).

## Install (one time)

```bash
cd ~/Shrinkhal-Github/phase-board-widget
bash install.sh
```

## Use it

- **Badge**: solid green **P0** = phase done · green outline **P7** = in progress · **–** = no phase docs yet
- **Click a row** → opens that phase doc (or HANDOFF); no doc → Terminal in the folder
- **Drag the header** to move · **double-click the header** → default spot
- **Resize it: drag the grip ⌟ in the bottom-right corner** → taller card = more rows · double-click the header also resets the size
- **Scroll the list** with the trackpad / mouse wheel to see the rest · the bottom fades while there is more below
- Change the focus projects: `FOCUS` at the top of `backend/phases.py`

## Run the backend alone

```bash
cd ~/Shrinkhal-Github/phase-board-widget/backend
python3 phases.py --print                 # table in the terminal
python3 -m unittest -v test_phases.py     # tests (10)
```

## Credits

- **Shrinkhal** ([@Shrinkhal01](https://github.com/Shrinkhal01)): idea, the phase routine it reads, testing on a real Mac, every git command
- **Claude** (Anthropic): pair programmer; wrote the backend, tests and widget with Shrinkhal
