#!/usr/bin/env python3
"""Breakeven frontier: for every loan rate and expense ratio, the most vacancy a deal can take before the lender's coverage test fails.

  python frontier.py deal.json        -> prints a table and writes frontier.csv (one row per rate, one column per expense ratio)

Each cell is solved exactly (no simulation):  NOI = rent x (1 - (vacancy - base_vacancy)) - rent x expense_ratio  >=  dscr x annual debt service.
"""
import csv, json, sys
import numpy as np


def run(d):
    loan, rent, vac0, dscr, years = d['loan'], d['rent'], d['base_vacancy'], d.get('dscr_required', 1.25), d['amort_years']
    rates = np.round(np.arange(d['rate_from'], d['rate_to'] + 1e-9, d['rate_step']), 5)
    opx = np.round(np.arange(d['expense_from'], d['expense_to'] + 1e-9, d['expense_step']), 5)
    grid = np.zeros((len(rates), len(opx)))
    for i, r in enumerate(rates):
        m = r / 12
        pay = loan * m / (1 - (1 + m) ** -(12 * years)) * 12
        grid[i] = vac0 + 1 - opx - dscr * pay / rent
    return rates, opx, grid


if __name__ == '__main__':
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    rates, opx, g = run(d)
    print(f'{g.size:,} combinations solved')
    pick = d.get('show_expense_ratios', [float(opx[0]), float(opx[len(opx) // 2]), float(opx[-1])])
    cols = [int(np.argmin(abs(opx - e))) for e in pick]
    print('rate'.ljust(8) + ''.join(f'exp {opx[c]:.1%}'.rjust(12) for c in cols))
    for r in d.get('show_rates', [float(rates[0]), float(rates[len(rates) // 2]), float(rates[-1])]):
        i = int(np.argmin(abs(rates - r)))
        print(f'{rates[i]:.2%}'.ljust(8) + ''.join(f'{100 * g[i, c]:.1f}% vac'.rjust(12) for c in cols))
    with open('frontier.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['rate'] + [f'{e:.3f}' for e in opx])
        for r, row in zip(rates, g):
            w.writerow([f'{r:.4f}'] + [f'{v:.4f}' for v in row])
    print('negative = the deal fails the test even at the base vacancy')
