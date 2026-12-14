// Small-lot for-sale development engine (monthly). Shared by the slider page and the node test.
function irr(cfs) {
  // monthly IRR by bisection; returns null if no sign change
  const npv = r => cfs.reduce((s, c, t) => s + c / Math.pow(1 + r, t), 0);
  let lo = -0.99, hi = 1.0;
  if (npv(lo) * npv(hi) > 0) return null;
  for (let i = 0; i < 50; i++) {   // 50 halvings: monthly rate precise to ~1e-15
    const mid = (lo + hi) / 2;
    if (npv(lo) * npv(mid) <= 0) hi = mid; else lo = mid;
  }
  return (lo + hi) / 2;
}

function run(p, opt) {
  const wantIrr = !opt || opt.irr !== false;   // IRR is the slow part; sensitivity sweeps skip it unless needed
  const homes = Math.max(1, Math.round(p.homes));
  const gsf = homes * p.home_sf;                                   // total building SF
  // ---- budget (before financing) ----
  const land = p.land + p.land_close_pct * p.land;
  const demo = p.demo;
  const hard = gsf * p.hard_psf + homes * p.site_per_home;         // vertical + per-home site/flood/methane
  const cont = hard * p.cont_pct;
  const gc = (hard + cont) * p.gc_pct;
  const soft = homes * p.soft_per_home;
  const fees = homes * p.fees_per_home;
  const P = Math.round(p.predev_m), C = Math.round(p.build_m);
  const carry = p.carry_m * (P + C);                                // tax/insurance/security while held
  const base = land + demo + hard + cont + gc + soft + fees + carry;

  // ---- sales ----
  const price = p.price_psf * p.home_sf * Math.pow(1 + p.price_growth, (P + C) / 12);
  const net_price = price * (1 - p.sell_pct);
  const first_sale = P + C + 1 - Math.round(p.presale_m);           // closing month of the first home
  const pace = Math.max(0.25, p.pace);
  const sales = new Array(400).fill(0);
  let sold = 0, m = first_sale;
  while (sold < homes - 1e-9) { const n = Math.min(pace, homes - sold); sales[m] += n; sold += n; m++; }
  const last_sale = m - 1;
  const T = Math.max(last_sale, P + C) + 1;

  // ---- monthly costs (unlevered) ----
  const cost = new Array(T).fill(0);
  cost[0] += land;
  const pre = soft * 0.6;                                           // design/engineering in pre-development
  for (let t = 1; t <= P; t++) cost[t] += pre / Math.max(P, 1) + p.carry_m;
  if (P === 0) cost[0] += pre;
  cost[P] += fees;                                                  // permits/fees paid at permit issuance
  const vert = (hard + cont + gc + demo + soft * 0.4) * Math.pow(1 + p.cost_growth, P / 12);
  const escal = vert - (hard + cont + gc + demo + soft * 0.4);
  for (let t = P + 1; t <= P + C; t++) cost[t] += vert / C + p.carry_m;
  const rev = new Array(T).fill(0);
  for (let t = 0; t < T; t++) rev[t] = sales[t] * net_price;
  const tdc_unlev = base + escal;

  // ---- financing: equity first, then loan draws; interest capitalized; sales repay loan first ----
  const commit = p.ltc * tdc_unlev;
  const eq_req = tdc_unlev - commit;
  let eq_in = 0, bal = 0, drawn = 0, interest = 0, points = 0, pointsPaid = false;
  const eqcf = new Array(T).fill(0), lev_bal = new Array(T).fill(0);
  for (let t = 0; t < T; t++) {
    let need = cost[t];
    // equity tranche
    const e = Math.min(need, Math.max(0, eq_req - eq_in)); eq_in += e; need -= e; eqcf[t] -= e;
    if (need > 0 && !pointsPaid) { points = p.points * commit; eqcf[t] -= points; pointsPaid = true; }
    const d = Math.min(need, Math.max(0, commit - drawn)); drawn += d; bal += d; need -= d;
    if (need > 0) eqcf[t] -= need;                                // overrun above commitment -> equity
    const i = bal * p.rate / 12; interest += i; bal += i;           // capitalized
    let cash = rev[t];
    const pay = Math.min(cash, bal); bal -= pay; cash -= pay;
    if (t === T - 1 && bal > 0) { eqcf[t] -= bal; bal = 0; }       // payoff at end
    eqcf[t] += cash; lev_bal[t] = bal;
  }
  const unlev = cost.map((c, t) => rev[t] - c);
  const revenue = rev.reduce((a, b) => a + b, 0);
  const tdc = tdc_unlev + interest + points;
  const profit_u = revenue - tdc_unlev, profit_l = revenue - tdc;
  let cum = 0, peak = 0; const cumEq = [];
  for (const c of eqcf) { cum += c; peak = Math.min(peak, cum); cumEq.push(cum); }
  let cumU = 0, peakU = 0; for (const c of unlev) { cumU += c; peakU = Math.min(peakU, cumU); }
  const ann = r => r === null ? null : Math.pow(1 + r, 12) - 1;
  const be_price = (tdc / homes) / (1 - p.sell_pct) / Math.pow(1 + p.price_growth, (P + C) / 12);
  const be_psf = be_price / p.home_sf;
  return {
    homes, gsf, land, demo, hard, cont, gc, soft, fees, carry, escal, interest, points, tdc, tdc_unlev,
    price, revenue, profit_u, profit_l, months: T, last_sale, first_sale,
    margin: profit_l / (price * homes), yoc: profit_l / tdc, yoc_u: profit_u / tdc_unlev,
    irr_u: wantIrr ? ann(irr(unlev)) : null, irr_l: wantIrr ? ann(irr(eqcf)) : null, peak_eq: -peak, peak_u: -peakU,
    coc: profit_l / (-peak), em: (profit_l + -peak) / (-peak), be_price, be_psf, cumEq,
    per_home: profit_l / homes, cost_per_home: tdc / homes,
    // code checks (statute screens; not approvals)
    lot_avg: p.lot_sf / homes, far: gsf / p.lot_sf,
    net_hab: p.home_sf * p.net_ratio,
    height: p.stories * p.ftf + p.parapet + p.flood_raise,
  };
}
if (typeof module !== "undefined") module.exports = { run, irr };
