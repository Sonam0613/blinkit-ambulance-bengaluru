import os
"""Bengaluru 10-minute ambulance coverage: outside-in estimate.
Reads data from ambulance_data, writes intermediate results to scratchpad/work.
"""
import json, math, os, sys, time, pickle
import numpy as np
import h3, rasterio
from rasterio.windows import from_bounds
from shapely.geometry import shape, Point, mapping
from shapely.ops import unary_union
from shapely import make_valid
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "raw")
SCR = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(SCR, "work"); os.makedirs(WORK, exist_ok=True)
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)

# ---------- 1. boundary + hexes ----------
wards = json.load(open(os.path.join(SCR, "dl", "BBMP.geojson"), encoding="utf-8"))["features"]
ward_geoms = [make_valid(shape(f["geometry"])).buffer(0) for f in wards]
ward_names = [f["properties"]["KGISWardName"] for f in wards]
city = unary_union(ward_geoms).buffer(0)
log("wards", len(wards), "city area km2 approx", round(city.area * 111.32 * 111.32 * math.cos(math.radians(12.97)), 1))
cells = sorted(h3.geo_to_cells(mapping(city), 8))
cidx = {c: i for i, c in enumerate(cells)}
N = len(cells)
cent = np.array([h3.cell_to_latlng(c) for c in cells])  # lat, lon
log("hexes", N, "avg area km2", round(h3.average_hexagon_area(8, "km^2"), 3))

# ward for each hex centroid
from shapely.strtree import STRtree
tree = STRtree(ward_geoms)
def ward_of(lat, lon):
    p = Point(lon, lat)
    for i in tree.query(p):
        if ward_geoms[i].contains(p): return ward_names[i]
    i = tree.nearest(p); return ward_names[i]
hex_ward = [ward_of(la, lo) for la, lo in cent]

# ---------- 2. population ----------
minx, miny, maxx, maxy = city.bounds
with rasterio.open(os.path.join(DATA, "ind_pop_2020_100m_constrained.tif")) as r:
    win = from_bounds(minx - .01, miny - .01, maxx + .01, maxy + .01, r.transform).round_offsets().round_lengths()
    arr = r.read(1, window=win); tr = r.window_transform(win); nod = r.nodata
rows, cols = np.where((arr != nod) & (arr > 0))
vals = arr[rows, cols].astype(float)
xs = tr.c + (cols + .5) * tr.a; ys = tr.f + (rows + .5) * tr.e
pop = np.zeros(N)
for la, lo, v in zip(ys, xs, vals):
    i = cidx.get(h3.latlng_to_cell(la, lo, 8))
    if i is not None: pop[i] += v
log("population in hexes", round(pop.sum()))

# ---------- 3. road graph ----------
SPEED = {"motorway": 60, "trunk": 50, "primary": 40, "secondary": 35, "tertiary": 30, "unclassified": 22,
         "residential": 20, "living_street": 12, "motorway_link": 35, "trunk_link": 32, "primary_link": 30,
         "secondary_link": 28, "tertiary_link": 25}
d = json.load(open(os.path.join(DATA, "roads.json"), encoding="utf-8"))["elements"]
nodes = {}; ways = []
for e in d:
    if e["type"] == "node": nodes[e["id"]] = (e["lat"], e["lon"])
    elif e["type"] == "way": ways.append(e)
del d
nid = {}; nll = []
def ix(n):
    if n not in nid: nid[n] = len(nll); nll.append(nodes[n])
    return nid[n]
def hav(a, b):
    la1, lo1 = map(math.radians, a); la2, lo2 = map(math.radians, b)
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))
U, V, W = [], [], []
for w in ways:
    t = w.get("tags", {}); hw = t.get("highway")
    if hw not in SPEED: continue
    ns = [n for n in w["nodes"] if n in nodes]
    if len(ns) < 2: continue
    ow = t.get("oneway", "no")
    fwd, back = True, True
    if ow in ("yes", "1", "true") or hw in ("motorway",) or t.get("junction") in ("roundabout", "circular"):
        back = False
    if ow == "-1": fwd, back = False, True
    if ow == "no": fwd, back = True, True
    sp = SPEED[hw]
    for a, b in zip(ns[:-1], ns[1:]):
        ia, ib = ix(a), ix(b); km = hav(nodes[a], nodes[b]); m = km / sp * 60
        if fwd: U.append(ia); V.append(ib); W.append(m)
        if back: U.append(ib); V.append(ia); W.append(m)
nll = np.array(nll); NN = len(nll)
G = csr_matrix((np.array(W) + 1e-6, (U, V)), shape=(NN, NN))
ncomp, lab = connected_components(G, directed=True, connection="strong")
big = np.bincount(lab).argmax(); keep = np.where(lab == big)[0]
log("graph nodes", NN, "edges", len(W), "largest SCC nodes", len(keep))
G = G[keep][:, keep].tocsr(); gll = nll[keep]
GT = G.T.tocsr()
coslat = math.cos(math.radians(12.97))
def proj(ll): ll = np.asarray(ll); return np.c_[ll[:, 1] * 111.32 * coslat, ll[:, 0] * 110.57]
kd = cKDTree(proj(gll))
ACC = 15.0  # km/h off-network access (assumption)
def snap(ll):
    dist, j = kd.query(proj(ll)); return j, dist / ACC * 60
hex_node, hex_acc = snap(cent)
log("median hex access min", round(float(np.median(hex_acc)), 2), "max", round(float(hex_acc.max()), 2))

# ---------- free-flow drive matrix: candidate hex -> hex ----------
LIMIT = 40.0
def drive_rows(src_nodes, graph=G):
    out = np.full((len(src_nodes), N), np.inf)
    for s in range(0, len(src_nodes), 40):
        D = dijkstra(graph, indices=src_nodes[s:s + 40], limit=LIMIT)
        out[s:s + 40] = D[:, hex_node]
    return out
M = drive_rows(hex_node)  # M[j, h] drive free-flow minutes from candidate j to hex h
log("candidate matrix done")

LIVE = [("Domlur", 12.9610, 77.6387), ("Indiranagar", 12.9719, 77.6412), ("BTM Layout", 12.9166, 77.6101), ("Bommanahalli", 12.9089, 77.6239)]
live_ll = np.array([[a, b] for _, a, b in LIVE]); live_node, live_acc = snap(live_ll)
L = drive_rows(live_node)

# hospitals
H = json.load(open(os.path.join(DATA, "hospitals.json"), encoding="utf-8"))["elements"]
hosp = []
for e in H:
    if "lat" in e: la, lo = e["lat"], e["lon"]
    elif "center" in e: la, lo = e["center"]["lat"], e["center"]["lon"]
    else: continue
    hosp.append((la, lo, e.get("tags", {}).get("name", "")))
hosp_ll = np.array([[a, b] for a, b, _ in hosp])
# dedupe near-identical points (node+way duplicates)
_, uq = np.unique(np.round(hosp_ll, 4), axis=0, return_index=True); hosp = [hosp[i] for i in sorted(uq)]
hosp_ll = np.array([[a, b] for a, b, _ in hosp])
hosp_node, hosp_acc = snap(hosp_ll)
# reverse graph multi-source: time from any node to nearest hospital. Add hospital access via per-source offset:
# approximate by running min_only on reverse graph from hospital nodes (access added afterwards using source index)
Dh, pred, srcs = dijkstra(GT, indices=hosp_node, min_only=True, return_predecessors=True, limit=120)
hex_hosp_drive = Dh[hex_node]
src_of_hex = srcs[hex_node]
node_to_hosp = {}
for k, n in enumerate(hosp_node): node_to_hosp.setdefault(n, k)
hex_hosp_idx = np.array([node_to_hosp.get(s, -1) for s in src_of_hex])
hex_hosp_acc = np.array([hosp_acc[k] if k >= 0 else 0 for k in hex_hosp_idx])
log("hospitals", len(hosp), "median ff drive to nearest", round(float(np.median(hex_hosp_drive)), 2))

pickle.dump(dict(cells=cells, cent=cent, pop=pop, hex_ward=hex_ward, hex_node=hex_node, hex_acc=hex_acc, M=M, L=L,
                 LIVE=LIVE, live_acc=live_acc, live_node=live_node, hosp=hosp, hosp_acc=hosp_acc,
                 hex_hosp_drive=hex_hosp_drive, hex_hosp_acc=hex_hosp_acc, hex_hosp_idx=hex_hosp_idx,
                 city=city, ward_geoms=ward_geoms, ward_names=ward_names, gll=gll),
            open(os.path.join(WORK, "base.pkl"), "wb"))
# save graph for calibration routes
pickle.dump(dict(G=G, gll=gll), open(os.path.join(WORK, "graph.pkl"), "wb"))
log("saved")
