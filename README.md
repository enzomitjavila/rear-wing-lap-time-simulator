# Rear-wing CFD → lap-time simulator

![Winning rear wing by circuit](images/charts/winning_wing_by_circuit.png)

I drew and CADed a baseline rear wing in Autodesk Fusion, ran CFD on it and four variants (Flap -15, and three S1223-based wings), then fed the downforce and drag of each wing into my own Python lap-time simulator on six real racing lines. The question: which wing is fastest on which track?

**Short answer:** the wing with the best L/D is not the fastest everywhere. It wins on the long-straight tracks (Monza, Spa), while the Flap -15 wing wins on the tighter ones.

## Results

Lap-time gap vs. the Original wing, in seconds (negative = faster):

| Circuit | Flap -15 | S1223 v1 | S1223 v2 | S1223 v3 | Winner |
|---|---|---|---|---|---|
| Monza | -0.316 | **-0.637** | -0.347 | -0.514 | S1223 v1 |
| Spa | -0.330 | **-0.550** | -0.228 | -0.466 | S1223 v1 |
| Silverstone | **-0.184** | -0.078 | +0.127 | -0.121 | Flap -15 |
| Suzuka | **-0.168** | -0.025 | +0.166 | -0.084 | Flap -15 |
| Catalunya | **-0.063** | +0.242 | +0.341 | +0.115 | Flap -15 |
| Budapest | -0.001 | +0.474 | +0.525 | +0.284 | tie (Original ≈ Flap -15) |

CFD inputs (downforce / drag at 250 km/h, in `wings.csv`):

| Wing | Downforce [N] | Drag [N] | L/D |
|---|---|---|---|
| Original | 2570 | 1028 | 2.50 |
| Flap -15 | 2454 | 871 | 2.82 |
| S1223 v1 | 1820 | 569 | 3.20 |
| S1223 v2 | 1855 | 694 | 2.67 |
| S1223 v3 | 2066 | 686 | 3.01 |

More charts are in [`images/charts/`](images/charts) and the CFD pressure/wake images in [`cfd_images/`](cfd_images). S1223 v3 has no CFD images yet.

## How to run

1. Install the libraries: `pip install -r requirements.txt` (numpy, scipy, matplotlib).
2. Open `lap_time_better.py` in Spyder and press F5, or run `python lap_time_better.py`.
3. Type a circuit name when asked (e.g. `Budapest`, `Catalunya`, `Monza`).
4. The diagrams are shown and a summary PDF is written to `output/`.

Paths are relative to the script, so the folder can be moved or renamed.

## Repository structure

| Item | What it is |
|---|---|
| `lap_time_better.py` | The simulator (steps 0 to 8) |
| `wings.csv` | CFD downforce and drag per wing; first row is the reference wing |
| `racelines/` | 25 circuit racing lines (x, y in metres) + licence |
| `cfd_images/` | CFD section and wake images for 4 wings (used by the PDF summary) |
| `images/charts/` | Result charts |
| `paper/` | LaTeX source of the write-up (see `paper/README_EDITING.md`) |

## Model in one paragraph

Quasi-steady-state point-mass model: m = 800 kg, μ = 1.75, P = 740 kW, rolling resistance 0.012. The corner speed limit is v = √(μg / (κ − μ·a_aero)) with a_aero = ρ·ClA/(2m), capped at 120 m/s. A forward pass (power, drag, friction circle) and a backward pass (braking) are combined, and lap time is Σ ds / v with ds ≈ 2 m. Wing forces are scaled from the CFD at 250 km/h into ClA and CdA; the rest of the car is a fixed body (ClA = 3.6 m², CdA = 0.85 m²).

## Adding things

- **New wing:** add a row to `wings.csv` (name, downforce_N, drag_N at 250 km/h) and, for the PDF image, add its two images to `cfd_images/` and a line in `WING_IMAGES` in step 8.
- **Car assumptions** (mass, power, grip, ...) are in steps 2 and 5 and described in the header of the script.

## Limitations

The point-mass model ranks wings; it does not predict real lap times. The wings were simulated in free air (no car, ground effect or wheels), and there is no tyre, load-transfer or aero-balance model. See the header of `lap_time_better.py` for the full list.

## Credits

- Rear-wing CFD and simulator: Enzo Mitjavila.
- Racing lines: [TUM FTM racetrack-database](https://github.com/TUMFTM/racetrack-database), LGPL-3.0. The licence file is in `racelines/`.
