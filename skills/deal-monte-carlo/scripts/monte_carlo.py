#!/usr/bin/env python3
"""Run thousands of versions of one apartment deal and report how often it breaks the lender's coverage test.

  python monte_carlo.py deal.json            -> prints a summary and writes monte_carlo.json

Every range in the file is YOUR assumption. The output is only as good as those ranges.
Draw order (rate, vacancy, expenses, rent growth, expense growth, exit cap) and the seed are fixed, so a run is repeatable.
"""
import json, sys
import numpy as np


def run(d):
    rng = np.random.default_rng(d.get('seed', 42)); N = d.get('runs', 10000)
    tri = lambda lo, mode, hi: rng.triangular(lo, mode, hi, N)
    R = d['ranges']
    rate, vac, opx = tri(*R['rate']), tri(*R['vacancy']), tri(*R['expense_ratio'])
    rg, eg, xcap = tri(*R['rent_growth']), tri(*R['expense_growth']), tri(*R['exit_cap'])
    price, loan, rent, vac0, yrs = d['price'], d['loan'], d['rent'], d['base_vacancy'], d['hold_years']
    m = rate / 12
    pay = loan * m / (1 - (1 + m) ** -(12 * d['amort_years'])) * 12          # yearly debt service
    rent1 = rent * (1 - (vac - vac0))
    dscr1 = (rent1 - rent * opx) / pay
    cf = [rent1 * (1 + rg) ** y - rent * opx * (1 + eg) ** y - pay for y in range(yrs)]
    noi_next = rent1 * (1 + rg) ** yrs - rent * opx * (1 + eg) ** yrs
    n = 12 * d['amort_years']
    balance = loan * ((1 + m) ** n - (1 + m) ** (12 * yrs)) / ((1 + m) ** n - 1)
    sale = noi_next / xcap * (1 - d.get('sale_costs', 0.02)) - balance
    equity = price - loan
    flows = np.vstack([np.full(N, -equity)] + cf[:-1] + [cf[-1] + sale]).T

    def irr(row):
        lo, hi = -0.99, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if sum(c / (1 + mid) ** i for i, c in enumerate(row)) > 0 else (lo, mid)
        return (lo + hi) / 2
    irrs = np.array([irr(r) for r in flows])
    need = d.get('dscr_required', 1.25)
    below = dscr1 < need
    share = lambda mask: float(mask.mean())
    causes = d.get('cause_thresholds', {'rate': 0.0675, 'vacancy': 0.08, 'expense_ratio': 0.48})
    flag = ((rate > causes['rate']).astype(int) + (vac > causes['vacancy']) + (opx > causes['expense_ratio']))
    m0 = d['ranges']['rate'][1] / 12
    base_dscr = (rent - rent * (1 - d['base_noi'] / rent)) / (loan * m0 / (1 - (1 + m0) ** -(12 * d['amort_years'])) * 12)
    return dict(runs=N, base_dscr=float(base_dscr), mean_dscr=float(dscr1.mean()), median_dscr=float(np.median(dscr1)), p10_dscr=float(np.percentile(dscr1, 10)),
                share_below_required=share(below), share_dscr_below_1=share(dscr1 < 1), median_irr=float(np.median(irrs)), p10_irr=float(np.percentile(irrs, 10)),
                p90_irr=float(np.percentile(irrs, 90)), share_irr_negative=share(irrs < 0),
                share_of_failures_with_two_or_more_causes=float((flag[below] >= 2).mean()) if below.any() else 0.0,
                cause_thresholds=causes, histogram_dscr=np.histogram(dscr1, bins=24, range=(0.8, 2.0))[0].tolist())


if __name__ == '__main__':
    deal = json.load(open(sys.argv[1], encoding='utf-8'))
    res = run(deal)
    json.dump(res, open('monte_carlo.json', 'w'), indent=1)
    p = lambda x: f'{100 * x:.1f}%'
    print(f"{res['runs']:,} runs | base DSCR {res['base_dscr']:.2f} | average {res['mean_dscr']:.2f} | middle {res['median_dscr']:.2f}")
    print(f"below the {deal.get('dscr_required', 1.25)} lender test: {p(res['share_below_required'])} of runs | below 1.0: {p(res['share_dscr_below_1'])}")
    print(f"of the failures, {p(res['share_of_failures_with_two_or_more_causes'])} need two or more of: rate > {res['cause_thresholds']['rate']:.2%}, vacancy > {res['cause_thresholds']['vacancy']:.0%}, expenses > {res['cause_thresholds']['expense_ratio']:.0%}")
    print(f"{deal['hold_years']}-year IRR: middle {p(res['median_irr'])}, worst 10% below {p(res['p10_irr'])}, best 10% above {p(res['p90_irr'])}; negative in {p(res['share_irr_negative'])} of runs")
