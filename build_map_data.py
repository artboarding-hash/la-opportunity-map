"""Aggregate parcel_inputs.csv into a hex grid for the web map (web/hexes.json).
Two parcel sets: A = SB 684 eligible / likely / conditional; B = A + single-family lots that need vacancy.
Per hex: medians of the inputs, so the browser can recompute the score of a typical parcel when cost sliders move.
Top parcels per hex are ranked at the default assumptions below (no margin: value / cost)."""
import csv, json, math, re, pathlib, statistics as st, collections
D = pathlib.Path(__file__).resolve().parents[1] / "data"
OUT = pathlib.Path(__file__).parent

DEF = dict(hard=250, gc=0.07, soft=40000, fees=50000, sell=0.05, farcap=1.5, home=1500, prem=0.0)
LAT0, LON0, R = 34.05, -118.35, 350.0          # hex circumradius 350 m (~0.32 km2)
KX = math.cos(math.radians(LAT0)) * 111320; KY = 110540

def hex_of(lat, lon):
    x = (lon - LON0) * KX; y = (lat - LAT0) * KY
    q = (math.sqrt(3) / 3 * x - y / 3) / R; r = (2 / 3 * y) / R
    s = -q - r; rq, rr, rs = round(q), round(r), round(s)
    dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
    if dq > dr and dq > ds: rq = -rr - rs
    elif dr > ds: rr = -rq - rs
    return rq, rr
def hex_center(q, r):
    x = R * math.sqrt(3) * (q + r / 2); y = R * 1.5 * r
    return LAT0 + y / KY, LON0 + x / KX

def f(x):
    try: return float(x)
    except: return None

def parcel_calc(lot, cap, maxh, acq, ppsf, p=DEF):
    bsf = min(cap, p["farcap"] * lot)
    homes = min(maxh, max(1, round(bsf / p["home"])))
    rev = bsf * ppsf * (1 + p["prem"]) * (1 - p["sell"])
    cost = acq + bsf * p["hard"] * (1 + p["gc"]) + homes * (p["soft"] + p["fees"])
    return bsf, homes, rev, cost

A = ("Eligible", "Likely", "Conditional")
agg = {k: collections.defaultdict(list) for k in ("A", "B", "Ax", "Bx")}
allp = collections.Counter()
for r in csv.DictReader(open(D / "parcel_inputs.csv")):
    lat, lon = f(r["lat"]), f(r["lon"])
    if lat is None: continue
    h = hex_of(lat, lon); allp[h] += 1
    t = r["tier"]
    inA = t.startswith(A); inB = inA or t.startswith("Vacancy needed")
    if not inB: continue
    lot, cap, maxh, acq, ppsf = f(r["lot_sf"]), f(r["floor_area_cap"]), int(f(r["max_homes"]) or 0), f(r["acq_price_est"]), f(r["zip_ppsf_12mo"])
    if not (lot and cap and maxh and acq and ppsf): continue
    bsf, homes, rev, cost = parcel_calc(lot, cap, maxh, acq, ppsf)
    rec = (lot, cap, maxh, acq, ppsf, rev / cost, r)
    # reliable purchase price: recorded 2024-26 sale, or model with typical error <= 25% (residential types)
    rel = r["acq_basis"] == "Assessor, sold 2024-26" or (f(r["acq_typical_error"]) or 1) <= 0.25
    agg["Bx"][h].append(rec)
    if inA: agg["Ax"][h].append(rec)
    if rel:
        agg["B"][h].append(rec)
        if inA: agg["A"][h].append(rec)

# builder activity: LADBS new residential permits since 2023, excluding fire rebuilds
perm = collections.Counter(); small = collections.Counter()
for r in csv.DictReader(open(D / "raw/ladbs_new_res_2023.csv")):
    lat, lon = f(r["lat"]), f(r["lon"])
    if not lat: continue
    t = (r["work_desc"] or "").upper()
    if re.search(r"FIRE|PALISADES|EO ?1|REBUILD|LIKE.FOR.LIKE", t): continue
    if r["use_desc"] == "Accessory Dwelling Unit": continue
    h = hex_of(lat, lon); perm[h] += 1
    if re.search(r"SMALL LOT|SB ?684|SB ?1123", t): small[h] += 1

def top(recs, n=3):
    out = []
    for lot, cap, maxh, acq, ppsf, ratio, r in sorted(recs, key=lambda x: -x[5])[:n]:
        bsf, homes, rev, cost = parcel_calc(lot, cap, maxh, acq, ppsf)
        out.append({"a": r["address"].strip(), "ain": r["ain"], "z": r["zone"], "t": r["tier"], "lot": round(lot), "cap": round(cap),
                    "mh": maxh, "h": homes, "bsf": round(bsf), "acq": round(acq), "b": r["acq_basis"], "e": r["acq_typical_error"],
                    "ppsf": round(ppsf), "far": f(r["far_used"]), "fl": r["flood_sfha"], "hs": 1 if r["hillside"] else 0, "zc": r["zone_class"], "x": round(ratio, 2)})
    return out

hexes = []
for h in set(agg["Bx"]) | set(perm):
    lat, lon = hex_center(*h)
    o = {"q": h[0], "r": h[1], "lat": round(lat, 5), "lon": round(lon, 5), "np": allp[h], "pm": perm[h], "sl": small[h]}
    for k in ("A", "B", "Ax", "Bx"):
        recs = agg[k].get(h, [])
        if recs:
            med = lambda i: st.median(x[i] for x in recs)
            o[k] = {"n": len(recs), "lot": round(med(0)), "cap": round(med(1)), "mh": round(med(2)), "acq": round(med(3)),
                    "ppsf": round(med(4)), "x": round(med(5), 3), "top": top(recs)}
    hexes.append(o)
meta = {"R": R, "LAT0": LAT0, "LON0": LON0, "KX": KX, "KY": KY, "defaults": DEF, "n_hex": len(hexes),
        "nA": sum(h["A"]["n"] for h in hexes if "A" in h), "nB": sum(h["B"]["n"] for h in hexes if "B" in h)}
(OUT / "hexes.json").write_text(json.dumps({"meta": meta, "hexes": hexes}, separators=(",", ":")))
print(meta, (OUT / "hexes.json").stat().st_size // 1024, "KB")
