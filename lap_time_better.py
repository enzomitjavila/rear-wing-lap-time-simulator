# Lap time simulator


"""
LAP-TIME SIMULATOR: effect of rear-wing CFD results on lap time
================================================================
PURPOSE
    Compare rear-wing designs by turning their CFD downforce and drag into
    lap time on real circuits. The goal is to RANK the wings against each
    other. It is not to predict real lap times.

METHOD (quasi-steady-state, point-mass model)
    1. CFD forces at 250 km/h -> aero areas: ClA = downforce / q_ref and
       CdA = drag / q_ref, with q_ref = 0.5 * rho * v^2. Forces are assumed
       to scale with v^2.
    2. Racing line -> smooth spline -> points every 2 m -> curvature kappa.
    3. Corner speed limit at each point: v = sqrt(mu*g / (kappa - mu*a_aero)),
       where downforce adds grip (a_aero = 0.5*rho*ClA/m).
    4. Forward pass (acceleration): limited by engine power, tyre grip
       (friction circle), drag and rolling resistance.
    5. Backward pass (braking): limited by tyre grip (friction circle);
       drag and rolling resistance help.
    6. Final speed = lower of the two passes. Lap time = sum of ds / mean speed.

INPUTS AND WHERE THEY COME FROM
    - Wings (wings.csv): downforce and drag in N at 250 km/h, from my CFD.
    - Track: TUM FTM racetrack-database, racelines folder (minimum-curvature
      racing lines, LGPL-3.0). Only the x, y columns are used.
    - Car parameters (ASSUMPTIONS, not team data): mass 800 kg, power 740 kW,
      tyre friction mu = 1.75, rolling resistance 0.012, car body without rear
      wing ClA = 3.6 m2 and CdA = 0.85 m2.

LIMITATIONS
    CFD
    - Wings were simulated in free air: no car body, wheels, ground effect or
      interaction with the diffuser or the front wing wake.
    - Steady-state RANS gives one force per wing. Real downforce also changes
      with ride height, pitch, yaw and turbulence.
    - Forces are scaled with v^2; Reynolds number effects are ignored.
    Vehicle model
    - Point mass: no weight transfer, no front/rear aero balance, no suspension.
    - Constant tyre friction: no load sensitivity, no temperature or wear.
    - No gearbox or gear shifts, no DRS, no hybrid energy deployment.
    - No brake torque limit, so peak braking is much higher than a real car
      (about 8 g in this model).
    - Fixed mass (no fuel burn); no wind, air temperature or altitude changes.
    Track
    - The racing line is a theoretical minimum-curvature line, not a real
      driver's line. No elevation, banking or track width.
    - The layout version in the database may not match the current circuit
      (for example the Barcelona final chicane was removed in 2023).
    Numerics
    - Curvature depends on the spline smoothing and on ds = 2 m.
    - v_max = 120 m/s is only a numerical cap, not a real top speed.

HOW TO READ THE RESULTS
    - Absolute lap times are optimistic (perfect driver, ideal line).
      Catalunya came out at 1:16.9 against a real pole of 1:18.75 in 2022.
    - The ranking of wings is the reliable output. Differences of a few
      thousandths of a second (like Budapest, -0.001 s) are ties.
    - Not validated yet against real telemetry. Next step: compare with
      FastF1 speed traces.

HOW TO ADD A WING
    Add a row to wings.csv (name, downforce_N, drag_N at 250 km/h). The first
    row is the reference. Check the CFD set-up matches the other wings
    (speed, half or full model, 2D or 3D, same domain and turbulence model).
"""

# STEP 0: choose the circuit (everything below uses this choice)
import os

# every file is looked for next to this script, so the folder can be moved anywhere
try:
    BASE = os.path.dirname(os.path.abspath(__file__))
except NameError:                   # running a single cell: __file__ may not exist
    BASE = os.getcwd()

RACELINES = os.path.join(BASE, 'racelines')
ALIASES = {                         # extra names people use for the circuits in the database
    'barcelona': 'Catalunya', 'spain': 'Catalunya', 'montmelo': 'Catalunya',
    'hungaroring': 'Budapest', 'hungary': 'Budapest',
}

def ask_circuit(raceline_folder):
    """Ask the user for a circuit until the name matches a file in the racelines folder."""
    available = sorted(f[:-4] for f in os.listdir(raceline_folder) if f.endswith('.csv'))
    print("Available circuits:", ", ".join(available))
    while True:
        text = input("Which circuit do you want the diagrams for? ").strip()
        if text.lower() in ALIASES:
            return ALIASES[text.lower()]
        for name in available:
            if name.lower() == text.lower():
                return name
        print(f"'{text}' was not found. Try one of the names above.")

CIRCUIT = ask_circuit(RACELINES)
print("Circuit chosen:", CIRCUIT)


# STEP 1: Key data + constants

import numpy as np

RHO = 1.225      # air density in kg/m^3
V_REF = 250/3.6  # speed in CFD runs: 250kmh in ms

q_ref = 0.5 * RHO * V_REF**2   # dynamic pressure at the CFD speed
print("Dynamic pressure q_ref=", q_ref, "Pa")

wings = {
    'Original': (2570, 1028),     # (downforce N, drag N) from the CFD
    'Flap -15': (2454, 871),
    'S1223 v1': (1820, 569),
    }

for name, (downforce, drag) in wings.items():
    ClA = downforce / q_ref
    CdA = drag / q_ref
    print(f"{name:10s} ClA = {ClA:.3f} m^2   CdA = {CdA:.3f} m^2   L/D = {downforce/drag:.2f}")


# STEP 2: maximum speed through a corner

G = 9.81               # gravity, m/s^2
m = 800.0              # car mass, kg
mu = 1.75              # tyre-asphalt friction coefficient
ClA_body = 3.6         # downforce area of the car without the rear wing, m^2

def corner_speed(R, ClA):
    """Maximum speed (m/s) in a corner of radius R (m) for a total downforce area ClA (m^2)."""
    k = 1 / R                       # curvature, 1/m
    a_aero = 0.5 * RHO * ClA / m    # downforce acceleration per v^2
    denom = k - mu * a_aero
    if denom <= 0:                  # downforce beats the force needed: no limit
        return float('inf')
    return np.sqrt(mu * G /denom)

for name, (downforce, drag) in wings.items():
    ClA = ClA_body + downforce / q_ref       # car + specific rear wing ClA
    print(name, "Total ClA =", round(ClA, 3), "m^2")
    for R in [30, 60, 100, 200, 500]:
        print(f"    R = {R:4d} m  -->  {corner_speed(R, ClA) * 3.6:6.1f} km/h")
        
print("No downforce, R = 100 m:", round(corner_speed(100, 0) * 3.6, 1), "km/h")

# STEP 3: load the racing line and compute curvature

import matplotlib.pyplot as plt
from scipy.interpolate import splprep, splev

TRACK_FILE = os.path.join(RACELINES, CIRCUIT + '.csv')

def load_track(path, ds=2.0):
    pts = np.loadtxt(path, delimiter=',', comments = '#')[:, :2]      # x, y in metres
    pts = np.vstack([pts, pts[:1]])                                   # close the loop
    tck, _ = splprep([pts[:, 0], pts[:, 1]], s=len(pts) * 0.5, per=True)   # smooth periodic spline

    # measure the length of the curve with a fine sampling
    uu = np.linspace(0, 1, 20000)
    x, y = splev(uu, tck)
    seg = np.hypot(np.diff(x), np.diff(y))      # length of each tiny segment
    length = seg.sum()
    
    # choose points every ds metres along the curve
    n = int(length / ds)
    s_dense = np.concatenate([[0], np.cumsum(seg)])                        # distance at each fine point
    u_eq = np.interp(np.linspace(0, length, n, endpoint=False), s_dense, uu)
    
    # position, first and second derivative at those points
    x, y = splev(u_eq, tck)
    dx, dy = splev(u_eq, tck, der=1)
    ddx, ddy = splev(u_eq, tck, der=2)
    
    kappa = np.abs(dx * ddy - dy * ddx) / (dx ** 2 + dy ** 2) ** 1.5        # curvature, 1/m
    return dict(x=np.asarray(x), y=np.asarray(y), kappa=kappa, ds=length/n, length=length)

track = load_track(TRACK_FILE)
k = track['kappa']
print(f"length {track['length']:.1f} m | points {len(k)} | ds {track['ds']:.3f} m")
print(f"max curvature {k.max():.4f} 1/m -> min radius {1 / k.max():.1f} m")
print(f"median radius {1 / np.median(k):.0f} m")

# plot: the track coloured by curvature, and the curvature along the lap
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
sc = ax1.scatter(track['x'], track['y'], c=k, s=4, cmap='viridis_r')
ax1.set_aspect('equal')
ax1.set_title(f'{CIRCUIT} racing line (colour = curvature)')
plt.colorbar(sc, ax=ax1, label='κ (1/m)')

s_km = (np.arange(len(k)) + 1) * track['ds'] / 1000
ax2.plot(s_km, k, lw=1)
ax2.set_xlabel('Distance (km)')
ax2.set_ylabel('κ (1/m)')
ax2.set_title(f'{CIRCUIT}: Curvature along the lap')
plt.tight_layout()
plt.show()

# STEP 4: corner speed limit at every point of the lap
V_MAX = 120.0       # m/s, only a numerical cap (not the real top speed)

def corner_speeds(kappa, ClA, v_max=V_MAX):
    """Maximum speed (m/s) at every point, from the curvature array kappa (1/m)."""
    a_aero = 0.5 * RHO * ClA / m
    denom = kappa - mu * a_aero                # one value per point
    v_c = np.full(len(kappa), v_max)           # start with "no limit" everywhere
    ok = denom > 1e-9                          # point where grip lowers the speed
    v_c[ok] = np.minimum(v_max, np.sqrt(mu * G / denom[ok]))
    return v_c

s_km = (np.arange(len(k)) + 1) * track['ds'] / 1000    # distance along the lap, km

plt.figure(figsize=(12, 5))
for name, (downforce, drag) in wings.items():
    ClA = ClA_body + downforce / q_ref
    v_c = corner_speeds(track['kappa'], ClA)
    i = int(np.argmin(v_c))
    print(f"{name:9s} slowest corner {v_c.min() * 3.6:6.1f} km/h at {i * track['ds']:6.0f} m | "
          f"points with no grip limit: {np.mean(v_c >= V_MAX - 1e-9) * 100:4.1f} %")
    plt.plot(s_km, v_c * 3.6, lw=1, label=name)
    
plt.xlabel('Distance (km)')
plt.ylabel('Corner speed limit (km/h)')
plt.title(f'Maximum speed the grip allows at each point ({CIRCUIT})')
plt.legend()
plt.grid(alpha=0.3)
plt.show()

# STEP 5: forward pass (acceleration)

P = 740e3                # engine power at the wheels, W
crr = 0.012              # rolling resistance coefficient
CdA_body = 0.85          # drag area of the car WITHOUT the rear wing, m^2

def forward_pass(kappa, ds, ClA, CdA, v_c):
    a_aero = 0.5 * RHO * ClA / m         # downforce acceleration per v^2
    d_aero = 0.5 * RHO * CdA / m         # drag deceleration per v^2 
    N = len(kappa)
    
    def ax_avail(v, i):
        """Longitudinal acceleration the tyres can still give at point i (friction circle)."""
        a_lat = v * v * kappa[i]                   # grip already used for turning
        a_grip = mu * (G + a_aero * v * v)         # total grip available
        frac = max(0.0, 1.0 - (a_lat / a_grip)**2)
        return a_grip * np.sqrt(frac)
    
    i0 = int(np.argmin(v_c))
    order = np.roll(np.arange(N), -i0)
    
    v_f = np.empty(N)
    v_f[0] = v_c[order[0]]
    for j in range(N - 1):
        i, v = order[j], v_f[j]
        a = min(P / (m * max(v, 1.0)), ax_avail(v, i)) - d_aero * v * v - crr * G
        v_f[j + 1] = min(v_c[order[j + 1]], np.sqrt(max(v * v + 2 * a * ds, 0.0)))
        
    v_out = np.empty(N)
    v_out[order] = v_f               # back to the normal track order
    return v_out, i0

plt.figure(figsize=(12, 5))
for name, (downforce, drag) in wings.items():
    ClA = ClA_body + downforce / q_ref
    CdA = CdA_body + drag / q_ref
    v_c = corner_speeds(track['kappa'], ClA)
    v_f, i0 = forward_pass(track['kappa'], track['ds'], ClA, CdA, v_c)
    drops = np.sum((np.roll(v_f, -1) - v_f) * 3.6 < -10)
    print(f"{name:9s} top {v_f.max() * 3.6:6.1f} km/h at {np.argmax(v_f) * track['ds']:6.0f} m | "
          f"start index {i0} | drops >10 km/h in one step: {drops}")
    if name == 'Original':
        plt.plot(s_km, np.minimum(v_c, 100) * 3.6, color='lightgrey', lw=1, label='corner limit (step 4)')
        plt.plot(s_km, v_f * 3.6, lw=1.2, label='forward pass, Original')
        
plt.xlabel('Distance (km)')
plt.ylabel('Speed (km/h)')
plt.title(f' {CIRCUIT}: forward pass only, accelerates well but cannot brake')
plt.legend()
plt.grid(alpha=0.3)
plt.show()

# STEP 6: backward pass (braking) and lap time

def backward_pass(kappa, ds, ClA, CdA, v_f, i0):
    a_aero = 0.5 * RHO * ClA / m
    d_aero = 0.5 * RHO * CdA / m
    N = len(kappa)
    
    def ax_avail(v, i):
        a_lat = v * v * kappa[i]
        a_grip = mu * (G + a_aero * v * v)
        frac = max(0.0, 1.0 - (a_lat/a_grip)**2)
        return a_grip * np.sqrt(frac)
    
    order = np.roll(np.arange(N), -i0)      # same starting point as the forward pass
    vf = v_f[order]                         # forward-pass speeds in that order
    
    v_b= np.empty(N)
    v_b[-1] = vf[-1]
    for j in range(N - 1, 0, -1):           # go backwards along the lap
        i, v = order[j], v_b[j]
        a = ax_avail(v, i) + d_aero * v * v + crr * G         # braking: grip + drag + rolling
        v_b[j-1] = min(vf[j-1], np.sqrt(v * v + 2 * a * ds))
        
    v_out = np.empty(N)
    v_out[order] = v_b         # back to the normal track order
    return v_out

def lap_time(v, ds):
    v_avg = 0.5 * (v + np.roll(v, -1))      # average speed of each 2m segment
    return float(np.sum(ds/v_avg))          # time = distance / speed, summed

def fmt(t):
    return f"{int(t // 60)}:{t % 60:06.3f}"

results = {}
plt.figure(figsize=(12, 5))
for name, (downforce, drag) in wings.items():
    ClA = ClA_body + downforce / q_ref
    CdA = CdA_body + drag / q_ref
    v_c = corner_speeds(track['kappa'], ClA)
    v_f, i0 = forward_pass(track['kappa'], track['ds'], ClA, CdA, v_c)
    v = backward_pass(track['kappa'], track['ds'], ClA, CdA, v_f, i0)
    results[name] = lap_time(v, track['ds'])
    drops = np.sum((np.roll(v, -1) - v) * 3.6 < -10)
    print(f"{name:9s} {fmt(results[name])}  top {v.max() * 3.6:6.1f}  min {v.min() * 3.6:5.1f} km/h"
          f" | drops>10: {drops}")
    plt.plot(s_km, v * 3.6, lw=1.2, label=name)

base = results['Original']
print({n: round(t - base, 3) for n, t in results.items()})

plt.xlabel('Distance (km)')
plt.ylabel('Speed (km/h)')
plt.title(f'{CIRCUIT}: complete lap simulation (forward + backward pass)')
plt.legend()
plt.grid(alpha=0.3)
plt.show()


# STEP 6.5: CREATE WINGS.CSV (only if it doesn't exist yet)

WINGS_PATH = os.path.join(BASE, 'wings.csv')

if not os.path.exists(WINGS_PATH):
    with open(WINGS_PATH, 'w', encoding='utf-8') as f:
        f.write("""name,downforce_N,drag_N
Original,2570,1028
Flap -15,2454,871
S1223 v1,1820,569
S1223 v2,1855,694
S1223 v3,2066,686
""")
    print("created", WINGS_PATH)
else:
    print("wings.csv already exists, not touched")


# STEP 7: wings from a CSV file, and all circuits
import csv

WINGS_CSV = os.path.join(BASE, 'wings.csv')
CIRCUITS = ['Monza', 'Spa', 'Silverstone', 'Catalunya', 'Budapest']

def load_wings(path):
    """Read name, downforce (N) and drag (N) from a CSV file."""
    wings = {}
    with open(path, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            wings[row['name']] = (float(row['downforce_N']), float(row['drag_N']))
    
    return wings

def simulate_lap(track, ClA, CdA):
    """Run the three steps (corner limit, forward pass, backward pass) and return lap time and speeds."""
    v_c = corner_speeds(track['kappa'], ClA)
    v_f, i0 = forward_pass(track['kappa'], track['ds'], ClA, CdA, v_c)
    v = backward_pass(track['kappa'], track['ds'], ClA, CdA, v_f, i0)
    
    return lap_time(v, track['ds']), v

wings = load_wings(WINGS_CSV)
base_name = list(wings)[0]
best_per_circuit = {}

for circuit in CIRCUITS:
    track_c = load_track(os.path.join(RACELINES, circuit + '.csv'))
    laps = {}
    for name, (downforce, drag) in wings.items():
        ClA = ClA_body + downforce / q_ref
        CdA = CdA_body + drag / q_ref
        laps[name], _ = simulate_lap(track_c, ClA, CdA)

    print(f"\n{circuit} ({track_c['length'] / 1000:.2f} km)")
    for name in sorted(laps, key=laps.get):                      # fastest first
        print(f"  {name:10s} {fmt(laps[name])}   {laps[name] - laps[base_name]:+.3f} s")
    best_per_circuit[circuit] = min(laps, key=laps.get)

print("\nFastest wing per circuit:")
for circuit, name in best_per_circuit.items():
    print(f"  {circuit:12s} {name}")


# STEP 8: summary PDF for the chosen circuit
# Page 1: track map coloured by speed + lap times  |  Page 2: speed comparison  |  Page 3: winning wing
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection
import matplotlib.image as mpimg

# --- settings: change these ---------------------------------------------------------------
os.makedirs(os.path.join(BASE, 'output'), exist_ok=True)
PDF_FILE = os.path.join(BASE, 'output', 'summary_' + CIRCUIT + '.pdf')
IMAGES_FOLDER = os.path.join(BASE, 'cfd_images')
CFD_CREDIT = 'Rear-wing CFD: Enzo Mitjavila (Rear Wing 1.1)'        # shown in the footer

# wing name (exactly as in wings.csv): (pressure + velocity section, wake behind the wing)
WING_IMAGES = {
    'Original': ('original_seccio.png',        'original_estela.png'),
    'Flap -15': ('flap-15_seccio.png',         'flap-15_estela.png'),
    'S1223 v1': ('S1223_seccio.png',        'S1223_estela.png'),
    'S1223 v2': ('S1223_v2_seccio.png',  'S1223_v2_estela.png'),
    # 'S1223 v3': ('S1223_v3_seccio.png', 'S1223_v3_estela.png'),
}

# --- simulate every wing on the chosen circuit -----------------------------------------------
sim = {}
for name, (downforce, drag) in wings.items():
    ClA = ClA_body + downforce / q_ref
    CdA = CdA_body + drag / q_ref
    lap, v = simulate_lap(track, ClA, CdA)
    sim[name] = dict(lap=lap, v=v, down=downforce, drag=drag, ClA=ClA, CdA=CdA)

ref = list(wings)[0]                                   # first row of wings.csv = reference
ranked = sorted(sim, key=lambda n: sim[n]['lap'])      # fastest first
winner = ranked[0]
gap = sim[ranked[1]]['lap'] - sim[winner]['lap'] if len(ranked) > 1 else 0.0
tie = gap < 0.005                                      # under 5 ms: practically a tie

COLORS = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#6250d6', '#e34948', '#008300']
color = {name: COLORS[i % len(COLORS)] for i, name in enumerate(wings)}
A4 = (11.69, 8.27)                                     # landscape A4, inches
s_km = (np.arange(len(track['kappa'])) + 1) * track['ds'] / 1000
footer = ("Point-mass model: it ranks the wings, it does not predict real lap times. "
          f"Wings simulated in free air. {CFD_CREDIT}. Racing line: TUM FTM racetrack-database.")

def add_footer(fig):
    fig.text(0.04, 0.018, footer, fontsize=7.5, color='#52514e')

def add_title(fig, title, subtitle):
    fig.text(0.04, 0.945, title, fontsize=20, fontweight='bold')
    fig.text(0.04, 0.905, subtitle, fontsize=10.5, color='#52514e')

winner_text = (f"Fastest wing: {winner}" if not tie else f"Fastest wing: {winner} (practically tied with {ranked[1]})")
gain = sim[ref]['lap'] - sim[winner]['lap']            # seconds gained against the reference wing
vs_ref = f"{gain:.3f} s faster than {ref}" if winner != ref else f"{ref} is the reference wing"
subtitle = f"{winner_text}  |  lap {fmt(sim[winner]['lap'])}  |  {vs_ref}"

with PdfPages(PDF_FILE) as pdf:

    # ---------------- PAGE 1: map coloured by speed + lap times ----------------
    fig = plt.figure(figsize=A4)
    add_title(fig, f"{CIRCUIT}: rear-wing comparison", subtitle)

    ax_map = fig.add_axes([0.04, 0.10, 0.46, 0.76])
    v_w = sim[winner]['v'] * 3.6
    pts = np.column_stack([track['x'], track['y']]).reshape(-1, 1, 2)
    segs = np.concatenate([pts, np.roll(pts, -1, axis=0)], axis=1)
    lc = LineCollection(segs, cmap='viridis', linewidth=4, capstyle='round')
    lc.set_array(0.5 * (v_w + np.roll(v_w, -1)))
    lc.set_clim(v_w.min(), v_w.max())
    ax_map.add_collection(lc)
    ax_map.autoscale_view()
    ax_map.set_aspect('equal')
    ax_map.axis('off')
    ax_map.plot(track['x'][0], track['y'][0], 'o', ms=8, mfc='white', mec='black', mew=2, zorder=5)
    ax_map.set_title(f"Speed of the fastest wing ({winner}); white dot = start", loc='left', fontsize=10, color='#52514e')
    cb = fig.colorbar(lc, ax=ax_map, orientation='horizontal', fraction=0.04, pad=0.02, shrink=0.8)
    cb.set_label('Speed (km/h)')

    ax_bar = fig.add_axes([0.60, 0.52, 0.36, 0.34])
    gaps = [sim[n]['lap'] - sim[winner]['lap'] for n in ranked]
    bars = ax_bar.barh(range(len(ranked)), gaps, color=[color[n] for n in ranked])
    ax_bar.set_yticks(range(len(ranked)))
    ax_bar.set_yticklabels(ranked)
    ax_bar.scatter([0] * len(ranked), range(len(ranked)), color=[color[n] for n in ranked], s=40, zorder=5)  # marks 0 s
    ax_bar.invert_yaxis()
    ax_bar.set_xlabel('Time behind the fastest wing (s)')
    ax_bar.set_title('Lap time comparison', loc='left', fontsize=10, color='#52514e')
    for bar, n, g in zip(bars, ranked, gaps):
        ax_bar.text(bar.get_width() + max(gaps) * 0.02 + 0.012, bar.get_y() + bar.get_height() / 2,
                    f"{fmt(sim[n]['lap'])}  ({g:+.3f} s)", va='center', fontsize=8)
    ax_bar.set_xlim(0, max(max(gaps) * 1.7, 0.01))
    for side in ('top', 'right'):
        ax_bar.spines[side].set_visible(False)

    ax_tab = fig.add_axes([0.58, 0.10, 0.40, 0.34])
    ax_tab.axis('off')
    rows = []
    for n in ranked:
        s = sim[n]
        rows.append([n, fmt(s['lap']), f"{s['lap'] - sim[ref]['lap']:+.3f}", f"{s['v'].max() * 3.6:.0f}",
                     f"{s['v'].min() * 3.6:.0f}", f"{s['down'] / s['drag']:.2f}"])
    tab = ax_tab.table(cellText=rows, colLabels=['Wing', 'Lap', f'vs {ref} (s)', 'Top km/h', 'Min km/h', 'L/D'],
                       loc='upper center', cellLoc='center')
    tab.auto_set_font_size(False)
    tab.set_fontsize(8.5)
    tab.scale(1, 1.6)
    for (r, c), cell in tab.get_celld().items():
        cell.set_edgecolor('#c3c2b7')
        if r == 0:
            cell.set_text_props(fontweight='bold')
            cell.set_facecolor('#eef2f7')
        elif rows[r - 1][0] == winner:
            cell.set_text_props(fontweight='bold')
            cell.set_facecolor('#e6f4ec')
    add_footer(fig)
    pdf.savefig(fig)
    plt.close(fig)

    # ---------------- PAGE 2: speed comparison ----------------
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=A4, sharex=True)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.82, bottom=0.10, hspace=0.12)
    add_title(fig, f"{CIRCUIT}: speed comparison between wings", f"Speed along the lap and difference against {ref}")
    for n in wings:
        lw = 2.0 if n == winner else 1.1
        ax1.plot(s_km, sim[n]['v'] * 3.6, color=color[n], lw=lw, label=n + (' (fastest)' if n == winner else ''))
        if n != ref:
            ax2.plot(s_km, (sim[n]['v'] - sim[ref]['v']) * 3.6, color=color[n], lw=lw)
    ax1.set_ylabel('Speed (km/h)')
    ax1.legend(ncol=5, frameon=False, fontsize=8.5, loc='lower center')
    ax2.axhline(0, color='#898781', lw=1.2)
    ax2.set_ylabel(f'Speed minus {ref} (km/h)\n(above 0 = faster)')
    ax2.set_xlabel('Distance along the lap (km)')
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
        for side in ('top', 'right'):
            ax.spines[side].set_visible(False)
    add_footer(fig)
    pdf.savefig(fig)
    plt.close(fig)

    # ---------------- PAGE 3: image of the winning wing ----------------
    fig = plt.figure(figsize=A4)
    s = sim[winner]
    add_title(fig, f"Fastest wing at {CIRCUIT}: {winner}",
              f"CFD at 250 km/h: downforce {s['down']:.0f} N, drag {s['drag']:.0f} N, L/D {s['down'] / s['drag']:.2f}  |  "
              f"ClA {s['ClA'] - ClA_body:.2f} m2, CdA {s['CdA'] - CdA_body:.2f} m2 (wing only)")
    paths = WING_IMAGES.get(winner, ())
    titles = ['Pressure and velocity section', 'Wake behind the wing']
    slots = [[0.03, 0.08, 0.50, 0.78], [0.54, 0.08, 0.44, 0.78]]
    shown = 0
    for path, title, slot in zip(paths, titles, slots):
        full = os.path.join(IMAGES_FOLDER, path)
        if os.path.exists(full):
            ax_img = fig.add_axes(slot)
            ax_img.imshow(mpimg.imread(full))
            ax_img.axis('off')
            ax_img.set_anchor('N')                       # keep both images aligned at the top
            ax_img.set_title(title, fontsize=10, color='#52514e')
            shown += 1
        else:
            print("image not found:", full)
    if shown == 0:
        fig.text(0.5, 0.5, f"No CFD image found for '{winner}'.\nAdd it to WING_IMAGES in step 8.",
                 ha='center', va='center', fontsize=14, color='#52514e')
    add_footer(fig)
    pdf.savefig(fig)
    plt.close(fig)

print("PDF saved:", PDF_FILE)
