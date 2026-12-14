"""Independent check of engine.js: base case vs hand math, plus a Python re-implementation on random cases."""
import json, subprocess, random, pathlib
D = pathlib.Path(__file__).parent

def py_run(p):
    homes = max(1, round(p["homes"])); gsf = homes * p["home_sf"]
    land = p["land"] * (1 + p["land_close_pct"]); demo = p["demo"]
    hard = gsf * p["hard_psf"] + homes * p["site_per_home"]; cont = hard * p["cont_pct"]; gc = (hard + cont) * p["gc_pct"]
    soft = homes * p["soft_per_home"]; fees = homes * p["fees_per_home"]
    P, C = round(p["predev_m"]), round(p["build_m"]); carry = p["carry_m"] * (P + C)
    price = p["price_psf"] * p["home_sf"] * (1 + p["price_growth"]) ** ((P + C) / 12); net = price * (1 - p["sell_pct"])
    first = P + C + 1 - round(p["presale_m"]); pace = max(0.25, p["pace"])
    sales = {}; sold = 0; m = first
    while sold < homes - 1e-9:
        n = min(pace, homes - sold); sales[m] = sales.get(m, 0) + n; sold += n; m += 1
    last = m - 1; T = max(last, P + C) + 1
    cost = [0.0] * T; cost[0] += land
    for t in range(1, P + 1): cost[t] += soft * 0.6 / max(P, 1) + p["carry_m"]
    if P == 0: cost[0] += soft * 0.6
    cost[P] += fees
    core = hard + cont + gc + demo + soft * 0.4; vert = core * (1 + p["cost_growth"]) ** (P / 12)
    for t in range(P + 1, P + C + 1): cost[t] += vert / C + p["carry_m"]
    rev = [sales.get(t, 0) * net for t in range(T)]
    tdc_u = sum(cost)
    commit = p["ltc"] * tdc_u; eq_req = tdc_u - commit
    eq_in = bal = drawn = interest = points = 0.0; paid = False; eqcf = [0.0] * T
    for t in range(T):
        need = cost[t]; e = min(need, max(0, eq_req - eq_in)); eq_in += e; need -= e; eqcf[t] -= e
        if need > 0 and not paid: points = p["points"] * commit; eqcf[t] -= points; paid = True
        d = min(need, max(0, commit - drawn)); drawn += d; bal += d; need -= d
        if need > 0: eqcf[t] -= need
        i = bal * p["rate"] / 12; interest += i; bal += i
        cash = rev[t]; pay = min(cash, bal); bal -= pay; cash -= pay
        if t == T - 1 and bal > 0: eqcf[t] -= bal; bal = 0
        eqcf[t] += cash
    cum = peak = 0
    for c in eqcf: cum += c; peak = min(peak, cum)
    profit_l = sum(rev) - tdc_u - interest - points
    return {"tdc_unlev": tdc_u, "interest": interest, "profit_l": profit_l, "peak_eq": -peak, "coc": profit_l / -peak, "equity_sum": sum(eqcf)}

SL = json.loads(subprocess.run(["python3", "-c", "import build_calc as b, json; print(json.dumps(b.SL))"], cwd=D, capture_output=True, text=True).stdout.strip().splitlines()[-1])
base = {"ftf": 11, "parapet": 1.5, "net_ratio": 0.92, **{s[0]: s[5] for s in SL}}
random.seed(4)
cases = [base]
for _ in range(300):
    c = dict(base)
    for s in SL:
        lo, hi, st = s[2], s[3], s[4]; c[s[0]] = lo + st * random.randint(0, int(round((hi - lo) / st)))
    cases.append(c)
js = subprocess.run(["node", "-e", "const {run}=require('./engine.js');const cs=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                     "console.log(JSON.stringify(cs.map(c=>{const r=run(c);return {tdc_unlev:r.tdc_unlev,interest:r.interest,profit_l:r.profit_l,peak_eq:r.peak_eq,coc:r.coc}})))"],
                    cwd=D, input=json.dumps(cases), capture_output=True, text=True)
out = json.loads(js.stdout)
bad = 0; n = 0
for c, j in zip(cases, out):
    p = py_run(c)
    for k in ("tdc_unlev", "interest", "profit_l", "peak_eq", "coc"):
        n += 1
        if abs(p[k] - j[k]) > 1e-6 * max(1, abs(p[k])): bad += 1
    # identity: equity cash in/out sums to levered profit
    if abs(p["equity_sum"] - p["profit_l"]) > 1e-3: bad += 1; print("identity fail", p["equity_sum"], p["profit_l"])
b = out[0]
print("BASE tdc_unlev", round(b["tdc_unlev"]), "expected 3,314,500")
print("BASE interest", round(b["interest"]), "profit_l", round(b["profit_l"]), "peak_eq", round(b["peak_eq"]), "coc", round(b["coc"], 4))
print("cases", len(cases), "values", n, "mismatches", bad)
