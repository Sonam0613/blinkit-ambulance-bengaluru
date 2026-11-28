"""Final run used on the site: 2 live depots (Domlur, BTM Layout), peak factor 0.49.
Reads the drive-time matrices baked into map.html (built by analysis.py, model.py, build.py),
re-runs greedy coverage, tests every live-depot pairing, and solves the 4-depot case exactly.
Usage: python code/final_run.py"""
import os, json, base64, itertools
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
t = open(os.path.join(ROOT, "map.html"), encoding="utf-8").read()
i = t.find("const D=") + 8
D, _ = json.JSONDecoder().raw_decode(t, i)
dec = lambda s: (lambda v: np.where(v == 65535, np.inf, v / 100.0))(np.frombuffer(base64.b64decode(s), dtype=np.uint16).astype(float))
N = D["n"]; M = dec(D["M"]).reshape(N, N); LV = dec(D["L"]).reshape(-1, N)
pop = np.array(D["pop"], float); acc = np.array(D["acc"]); TOT = D["total_pop"]
F, DISPATCH, LIM = 0.49, 2.0, 10.0
RM = (DISPATCH + acc[:, None] + M / F + acc[None, :]) <= LIM

def live_cov(f=F):
    return np.min([DISPATCH + d["acc"] + LV[k] / f + acc for k, d in enumerate(D["live"])], axis=0) <= LIM

def greedy(cov, k):
    cov = cov.copy(); picks = []
    for _ in range(k):
        g = (RM & ~cov[None, :]) @ pop; j = int(np.argmax(g)); picks.append(j); cov |= RM[j]
    return picks, cov

def exact(cov, k=4):
    need = [h for h in range(N) if not cov[h] and pop[h] > 0]
    cand = [j for j in range(N) if RM[j, need].any()]
    nc, nh = len(cand), len(need)
    A = lil_matrix((nh + 1, nc + nh))
    for r, h in enumerate(need):
        A[r, nc + r] = 1
        for q, j in enumerate(cand):
            if RM[j, h]: A[r, q] = -1
    A[nh, :nc] = 1
    res = milp(np.concatenate([np.zeros(nc), -pop[need]]),
               constraints=LinearConstraint(A.tocsr(), np.r_[np.full(nh, -np.inf), k], np.r_[np.zeros(nh), k]),
               integrality=np.r_[np.ones(nc), np.zeros(nh)], bounds=Bounds(0, 1))
    return [cand[q] for q in range(nc) if res.x[q] > 0.5]

base = live_cov()
print("Live depots:", [d["name"] for d in D["live"]])
print("Today, 6 pm: %.1f%%  night: %.1f%%" % (pop[base].sum() / TOT * 100, pop[live_cov(1.0)].sum() / TOT * 100))
picks, cov = greedy(base, 10)
for q in range(10):
    c = base.copy()
    for j in picks[: q + 1]: c |= RM[j]
    print(q + 1, D["ward"][picks[q]], "%.1f%%" % (pop[c].sum() / TOT * 100))
ex = exact(base)
print("Exact 4-depot solve:", sorted(D["ward"][j] for j in ex))
