import os, json, math, pickle, csv, base64
import numpy as np, h3, pulp
from shapely.geometry import Point
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

SCR = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(SCR, "work")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
B = pickle.load(open(os.path.join(WORK, "base.pkl"), "rb"))
cells, cent, pop, M, L = B["cells"], B["cent"], B["pop"], B["M"], B["L"]
hex_acc, live_acc, LIVE = B["hex_acc"], B["live_acc"], B["LIVE"]
N = len(cells); TOT = pop.sum()
DISPATCH, PEAK, LIM = 2.0, 0.49, 10.0  # PEAK calibrated on 20 Google Maps 6 pm routes (data/calibration_routes_google_6pm.csv)

def resp(drive, acc_src, f):  # rows: sources, cols: hexes
    return 2.0 + acc_src[:, None] + drive / f + hex_acc[None, :]
def cov_share(R): return float(pop[(R.min(0) <= LIM)].sum() / TOT)

R_live_n, R_live_p = resp(L, live_acc, 1.0), resp(L, live_acc, PEAK)
today = dict(night=cov_share(R_live_n), peak=cov_share(R_live_p))
print("today", today)
# per-live depot share
for k, (nm, *_ ) in enumerate(LIVE):
    print(nm, round(cov_share(R_live_p[k:k+1]) * 100, 2), "% peak alone")

RC_p, RC_n = resp(M, hex_acc, PEAK), resp(M, hex_acc, 1.0)
covC = RC_p <= LIM  # candidate j covers hex h at peak
base_cov = R_live_p.min(0) <= LIM

def greedy(covC, base, k=10):
    cov = base.copy(); picks = []
    for _ in range(k):
        gain = (covC & ~cov[None, :]) @ pop
        j = int(np.argmax(gain)); picks.append(j); cov |= covC[j]
    return picks
picks = greedy(covC, base_cov)
steps = []
cov = base_cov.copy(); covn = R_live_n.min(0) <= LIM
for j in picks:
    cov |= covC[j]; covn |= RC_n[j] <= LIM
    steps.append(dict(hex=cells[j], lat=float(cent[j,0]), lon=float(cent[j,1]), ward=B["hex_ward"][j],
                      peak=float(pop[cov].sum()/TOT), night=float(pop[covn].sum()/TOT)))
for i, s in enumerate(steps, 1): print(i, s["ward"], round(s["peak"]*100, 1), round(s["night"]*100, 1))

# exact k=4 MCLP
prob = pulp.LpProblem("mclp", pulp.LpMaximize)
x = [prob.add_variable(f"x{j}", 0, 1, cat="Binary") for j in range(N)]
need = [h for h in range(N) if not base_cov[h] and pop[h] > 0]
y = {h: prob.add_variable(f"y{h}", 0, 1) for h in need}
prob += pulp.lpSum(pop[h] * y[h] for h in need)
prob += pulp.lpSum(x) == 4
for h in need:
    js = np.where(covC[:, h])[0]
    prob += y[h] <= pulp.lpSum(x[j] for j in js)
STATUS = prob.solve(pulp.HiGHS(msg=False))
ex = [j for j in range(N) if x[j].value() > .5]
ex_share = float((pop[base_cov].sum() + sum(pop[h] * y[h].value() for h in need)) / TOT)
print("exact k=4", [B["hex_ward"][j] for j in ex], round(ex_share*100, 2), "greedy k=4", round(steps[3]["peak"]*100, 2), STATUS)

# named candidate areas (approximate area centres, my estimate)
CAND = [("Koramangala",12.9352,77.6245),("HSR Layout",12.9116,77.6474),("Bellandur",12.9260,77.6762),("Marathahalli",12.9569,77.7011),
        ("Whitefield",12.9698,77.7500),("Jayanagar",12.9308,77.5838),("JP Nagar",12.9063,77.5857),("Electronic City",12.8452,77.6602),
        ("Hebbal",13.0358,77.5970),("Malleshwaram",13.0035,77.5709)]
Gd = pickle.load(open(os.path.join(WORK, "graph.pkl"), "rb")); G, gll = Gd["G"], Gd["gll"]
coslat = math.cos(math.radians(12.97))
proj = lambda ll: np.c_[np.asarray(ll)[:,1]*111.32*coslat, np.asarray(ll)[:,0]*110.57]
kd = cKDTree(proj(gll))
cll = np.array([[a,b] for _,a,b in CAND]); dd, cn = kd.query(proj(cll)); cacc = dd/15*60
Dc = dijkstra(G, indices=cn, limit=40)[:, B["hex_node"]]
Rc = resp(Dc, cacc, PEAK)
cityc = B["city"]
cand_rows = []
for k, (nm, la, lo) in enumerate(CAND):
    add = (Rc[k] <= LIM) & ~base_cov
    inb = cityc.contains(Point(lo, la))
    # distance to nearest greedy pick (first 10)
    dmin = min(math.dist(proj([[la,lo]])[0], proj([[s["lat"], s["lon"]]])[0]) for s in steps)
    rank = None
    for i, s in enumerate(steps):
        if math.dist(proj([[la,lo]])[0], proj([[s["lat"], s["lon"]]])[0]) <= 2.5: rank = i+1; break
    cand_rows.append(dict(area=nm, lat=la, lon=lo, in_bbmp=bool(inb), added_peak_pop=float(pop[add].sum()),
                          added_peak_pct=float(pop[add].sum()/TOT), nearest_pick_km=round(dmin,2), greedy_pick_within_2_5km=rank,
                          drive=Dc[k], acc=float(cacc[k])))
cand_rows.sort(key=lambda r: -r["added_peak_pop"])
for r in cand_rows: print(r["area"], r["in_bbmp"], round(r["added_peak_pct"]*100,2), r["nearest_pick_km"], r["greedy_pick_within_2_5km"])

# nearest named area to each greedy pick (for the memo)
for s in steps:
    p = proj([[s["lat"], s["lon"]]])[0]
    nmn = min(CAND, key=lambda c: math.dist(p, proj([[c[1],c[2]]])[0]))
    s["nearest_candidate"] = nmn[0]; s["nearest_candidate_km"] = round(math.dist(p, proj([[nmn[1],nmn[2]]])[0]), 2)

# hospital leg
hh = B["hex_acc"] + B["hex_hosp_drive"]/PEAK + B["hex_hosp_acc"]
print("hospital leg peak: pop-weighted median", np.round(np.percentile(np.repeat(hh, np.maximum(pop/100,0).astype(int)), [50, 90]), 1),
      "share pop >15min", round(float(pop[hh > 15].sum()/TOT)*100, 1))

# ---------- crew planner ----------
trips_csv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "SIMULATED_ambulance_trips.csv")
if os.path.exists(trips_csv):
    rows = list(csv.DictReader(open(trips_csv, encoding="utf-8")))
    hc = np.bincount([int(r["hour"]) for r in rows], minlength=24).astype(float); HOUR = hc / hc.sum()
    JOB = float(np.mean([float(r["total_trip_min"]) for r in rows])); HOUR_SRC = "SIMULATED_ambulance_trips.csv"
else:
    # ASSUMPTION: CSV not found on this laptop; a typical urban EMS daily pattern is used instead
    w = [2.2,1.8,1.5,1.4,1.5,2.0,3.0,4.0,4.8,5.2,5.4,5.4,5.3,5.1,5.0,5.0,5.2,5.6,6.0,6.1,5.8,5.1,4.0,3.0]
    HOUR = np.array(w)/sum(w); JOB = 70.0; HOUR_SRC = "ASSUMED (SIMULATED_ambulance_trips.csv not found)"
print("hour source", HOUR_SRC, "job", JOB)

def erlang_c(c, a):
    if a <= 0: return 0.0
    if c <= a: return 1.0
    s, t = 1.0, 1.0
    for k in range(1, c): t *= a / k; s += t
    t *= a / c; last = t * c / (c - a)
    return last / (s + last)
def crews(a):
    c = 1
    while erlang_c(c, a) > 0.10: c += 1
    return c
def crew_plan(active_R, rate=1.0, job=JOB):
    assign = active_R.argmin(0); dpop = np.bincount(assign, weights=pop, minlength=active_R.shape[0])
    table = []
    for k in range(active_R.shape[0]):
        lam_day = dpop[k] * rate / 1e5
        hrs = [crews(lam_day * HOUR[h] * job / 60) for h in range(24)]
        shifts = [max(hrs[0:8]), max(hrs[8:16]), max(hrs[16:24])]
        table.append(dict(pop=float(dpop[k]), per_day=lam_day, hours=hrs, shifts=shifts, paramedic_shifts=sum(shifts)))
    return table
ROSTER = 1.3  # ASSUMPTION: roster factor for weekly offs, leave, training
act4 = np.vstack([R_live_p, RC_p[picks[:4]]])
plan4 = crew_plan(act4); plan0 = crew_plan(R_live_p)
ps4 = sum(t["paramedic_shifts"] for t in plan4); ps0 = sum(t["paramedic_shifts"] for t in plan0)
print("paramedic shifts/day live+4", ps4, "roster", math.ceil(ps4*ROSTER), "| live only", ps0, math.ceil(ps0*ROSTER))
for t in plan4: print(round(t["pop"]), round(t["per_day"],1), t["shifts"])

# ---------- calibration routes ----------
rng = np.random.default_rng(7)
popd = np.where(pop > 2000)[0]
P = proj(cent)
orig = [int(popd[rng.integers(len(popd))])]
while len(orig) < 20:
    dmin = np.min(np.linalg.norm(P[popd][:, None] - P[orig][None], axis=2), axis=1)
    orig.append(int(popd[np.argmax(dmin)]))
cal = []
for i, o in enumerate(orig):
    dist = np.linalg.norm(P[popd] - P[o], axis=1)
    ok = popd[(dist > 4) & (dist < 12) & np.isfinite(M[o, popd])]
    dst = int(rng.choice(ok))
    ff = M[o, dst] + hex_acc[o] + hex_acc[dst]
    cal.append(dict(pair_id=i+1, origin_ward=B["hex_ward"][o], origin_lat=round(cent[o,0],5), origin_lon=round(cent[o,1],5),
                    dest_ward=B["hex_ward"][dst], dest_lat=round(cent[dst,0],5), dest_lon=round(cent[dst,1],5),
                    straight_line_km=round(float(np.linalg.norm(P[o]-P[dst])),2),
                    model_freeflow_min=round(float(ff),1), model_peak_min=round(float(M[o,dst]/PEAK + hex_acc[o] + hex_acc[dst]),1),
                    google_maps_6pm_min="", google_maps_typical_range="", notes="",
                    google_maps_link=f"https://www.google.com/maps/dir/?api=1&origin={cent[o,0]:.5f},{cent[o,1]:.5f}&destination={cent[dst,0]:.5f},{cent[dst,1]:.5f}&travelmode=driving"))
with open(os.path.join(OUT, "calibration_routes_template.csv"), "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=list(cal[0].keys())); wr.writeheader(); wr.writerows(cal)

# ---------- payload for the page ----------
def enc(a):
    q = np.where(np.isfinite(a), np.minimum(np.round(a * 100), 65534), 65535).astype("<u2")
    return base64.b64encode(q.tobytes()).decode()
hexes = []
for i, c in enumerate(cells):
    b = h3.cell_to_boundary(c)
    hexes.append([[round(la, 5), round(lo, 5)] for la, lo in b])
outline = []
geoms = getattr(cityc, "geoms", [cityc])
for g in geoms:
    if g.area < 1e-5: continue
    gs = g.simplify(0.0008)
    outline.append([[round(y, 5), round(x, 5)] for x, y in gs.exterior.coords])
payload = dict(
    n=N, hexes=hexes, pop=[round(float(p)) for p in pop], ward=B["hex_ward"], acc=[round(float(a), 3) for a in hex_acc],
    cent=[[round(float(a),5), round(float(b),5)] for a,b in cent],
    M=enc(M), L=enc(L), live=[dict(name=n, lat=a, lon=b, acc=round(float(live_acc[k]),3)) for k,(n,a,b) in enumerate(LIVE)],
    hosp=enc(B["hex_hosp_drive"] + 0), hospacc=[round(float(a),3) for a in B["hex_hosp_acc"]],
    cand=[dict(area=r["area"], lat=r["lat"], lon=r["lon"], in_bbmp=r["in_bbmp"], acc=round(r["acc"],3)) for r in cand_rows],
    candD=enc(np.vstack([r["drive"] for r in cand_rows])),
    hour=[round(float(h), 5) for h in HOUR], hour_src=HOUR_SRC, job=round(JOB, 1), outline=outline,
    hosp_pts=[[round(a,5), round(b,5)] for a,b,_ in B["hosp"]], total_pop=round(float(TOT)))
json.dump(payload, open(os.path.join(WORK, "payload.json"), "w"), separators=(",", ":"))
res = dict(total_pop=TOT, today=today, steps=steps, exact4=dict(wards=[B["hex_ward"][j] for j in ex], share=ex_share,
           pts=[[float(cent[j,0]), float(cent[j,1])] for j in ex]),
           cand=[{k:v for k,v in r.items() if k != "drive"} for r in cand_rows], hour_src=HOUR_SRC, job=JOB,
           plan4=plan4, plan0=plan0, ps4=ps4, ps0=ps0, roster=ROSTER,
           hosp_leg=dict(median=float(np.median(hh)), share_over_15=float(pop[hh > 15].sum()/TOT), n_hosp=len(B["hosp"])))
json.dump(res, open(os.path.join(WORK, "results.json"), "w"), indent=1, default=float)
print("payload bytes", os.path.getsize(os.path.join(WORK, "payload.json")))



