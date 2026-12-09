#!/usr/bin/env python3
"""Ten-minute kill screen for an apartment listing (5+ units).
  python kill_screen.py deal.json            -> prints the 12 tests, the verdict and the highest price that passes; writes kill_screen.json

Every test returns PASS, ASK or KILL with the reason and, where it applies, the dollars. Nothing here is a valuation:
it tells you whether a listing is worth a full underwrite, and which questions to send the broker first.
Only the Python standard library is needed.
"""
import json
import sys


def payment(loan, rate, years):
    """yearly payment on a fully amortising loan"""
    r, n = rate / 12, years * 12
    return loan * r / (1 - (1 + r) ** -n) * 12 if r else loan / years


def loan_for_payment(pay_yearly, rate, years):
    r, n = rate / 12, years * 12
    return pay_yearly / 12 * (1 - (1 + r) ** -n) / r if r else pay_yearly * years


def underwrite(d, price):
    """the buyer's year-1 numbers at a given price, using the deal's own rents and the user's market floors"""
    m, ln = d['market'], d['loan']
    u = d['units']
    gpr = d.get('gross_potential_rent') or d['avg_rent'] * u * 12
    occ = max(min(d.get('occupancy', 0.95), m.get('occupancy_max', 0.95)), 0)
    egi = gpr * occ + d.get('other_income', 0)
    # expenses: the seller's figure with taxes re-set to the price, or the user's floor ratio, whichever is larger (never both)
    seller_exp = d.get('seller_expenses')
    tax_now = d.get('taxes_current', 0)
    tax_new = price * m['tax_rate_effective'] if m.get('tax_reassess_on_sale', True) else tax_now
    seller_adj = (seller_exp - tax_now + tax_new) if seller_exp is not None else 0
    exp = max(seller_adj, m['expense_ratio_min'] * egi)
    exp += m.get('reserves_per_unit', 250) * u
    noi = egi - exp
    loan_ltv = price * ln['ltv']
    pay_ltv = payment(loan_ltv, ln['rate'], ln['amort_years'])
    loan_dscr = loan_for_payment(noi / ln['dscr_min'], ln['rate'], ln['amort_years']) if noi > 0 else 0
    loan = max(0, min(loan_ltv, loan_dscr))
    pay = payment(loan, ln['rate'], ln['amort_years']) if loan else 0
    cash = price - loan + price * m.get('closing_costs', 0.03) + m.get('capex_per_unit', 0) * u
    return dict(gpr=gpr, occ=occ, egi=egi, exp=exp, tax_new=tax_new, noi=noi, loan_ltv=loan_ltv, dscr_at_ltv=noi / pay_ltv if pay_ltv else 0,
                loan=loan, loan_dscr=loan_dscr, pay=pay, cash=cash, coc=(noi - pay) / cash if cash else 0, cap=noi / price,
                breakeven=(exp + pay) / (gpr + d.get('other_income', 0)))


def tests(d):
    m, ln, p = d['market'], d['loan'], d['price']
    u = d['units']
    w = underwrite(d, p)
    out = []

    def t(name, status, why, dollars=None, kind='NOI'):
        out.append(dict(test=name, status=status, why=why, dollars=dollars, kind=kind))

    # 1 size
    t('Size', 'PASS' if u >= 5 else 'KILL', f"{u} units" + ('' if u >= 5 else ': under 5 units is a residential loan, not multifamily'))
    # 2 seller expenses
    se = d.get('seller_expenses')
    if se is None:
        t('Seller expenses', 'ASK', f"no expense figure given; using your floor of {m['expense_ratio_min']:.0%} of income. Ask for the T-12.")
    else:
        r = se / w['egi']
        st = 'PASS' if r >= m['expense_ratio_min'] else 'ASK'
        t('Seller expenses', st, f"seller shows {r:.0%} of income; your floor is {m['expense_ratio_min']:.0%}" + (f". Using ${w['exp'] - m.get('reserves_per_unit', 250) * u:,.0f} before reserves" if st == 'ASK' else ''))
    # 3 taxes reset on sale
    tn, tc = w['tax_new'], d.get('taxes_current', 0)
    jump = tn - tc
    t('Taxes after the sale', 'ASK' if jump > 0.15 * tc and jump > 0 else 'PASS', f"${tc:,.0f} today; about ${tn:,.0f} at your price and a {m['tax_rate_effective']:.2%} effective rate", -jump if jump > 0 else None, 'tax a year')
    # 4 occupancy
    occ = d.get('occupancy', 0.95)
    t('Occupancy', 'ASK' if occ < 0.88 or occ > m.get('occupancy_max', 0.95) else 'PASS',
      f"listing says {occ:.0%}; underwritten at {w['occ']:.0%}" + (' (capped at what a lender uses)' if occ > m.get('occupancy_max', 0.95) else '') + (' - check the rent roll for why units are empty' if occ < 0.88 else ''))
    # 5 cap rate on the real NOI
    cap, asked = w['cap'], d.get('asking_cap_rate')
    st = 'KILL' if cap < ln['rate'] - 0.01 else 'ASK' if cap < m['cap_rate'] else 'PASS'
    t('Real cap rate', st, f"{cap:.2%} on your NOI of ${w['noi']:,.0f}" + (f" (the listing says {asked:.2%})" if asked else '') + f"; your market cap is {m['cap_rate']:.2%}, the loan rate {ln['rate']:.2%}")
    # 6 coverage at the lender's leverage
    dl = w['dscr_at_ltv']
    st = 'KILL' if dl < 1.0 else 'ASK' if dl < ln['dscr_min'] else 'PASS'
    t('Loan coverage', st, f"{dl:.2f} at {ln['ltv']:.0%} loan-to-value and {ln['rate']:.2%}; the lender needs {ln['dscr_min']:.2f}")
    # 7 how much the lender will lend
    short = w['loan_ltv'] - w['loan']
    t('Loan size', 'PASS' if short <= 0 else 'ASK', f"coverage limits the loan to ${w['loan']:,.0f}" + (f", ${short:,.0f} less than {ln['ltv']:.0%} of the price" if short > 0 else f" ({ln['ltv']:.0%} of price)"), -short if short > 0 else None, 'loan')
    # 8 cash to close
    t('Cash to close', 'PASS' if w['cash'] <= d.get('cash_available', w['cash']) else 'KILL', f"${w['cash']:,.0f} down, closing costs and day-one repairs" + (f"; you have ${d['cash_available']:,.0f}" if 'cash_available' in d else ''))
    # 9 cash on cash
    st = 'KILL' if w['coc'] < 0 else 'ASK' if w['coc'] < m.get('coc_min', 0.06) else 'PASS'
    t('Cash-on-cash, year 1', st, f"{w['coc']:.1%} (${w['noi'] - w['pay']:,.0f} after the loan); your target is {m.get('coc_min', 0.06):.0%}")
    # 10 break-even occupancy
    be = w['breakeven']
    st = 'KILL' if be > 0.90 else 'ASK' if be > 0.85 else 'PASS'
    t('Break-even occupancy', st, f"{be:.0%} of rent must come in to pay expenses and the loan")
    # 11 price per unit
    ppu = p / u
    lo, hi = m.get('price_per_unit', [0, 10 ** 9])
    t('Price per unit', 'PASS' if lo <= ppu <= hi else 'ASK', f"${ppu:,.0f} a unit; your range ${lo:,}-${hi:,}")
    # 12 age
    yb = d.get('year_built')
    t('Age', 'ASK' if yb and yb < 1980 else 'PASS', (f"built {yb}" + (': ask about electrical, plumbing, roof and sewer line before you visit' if yb and yb < 1980 else '')) if yb else 'year built not given: ask')
    return out, w


def max_price(d):
    """highest price at which coverage at the lender's leverage, the real cap rate and cash-on-cash all pass"""
    lo, hi = d['price'] * 0.3, d['price'] * 1.5
    def ok(p):
        w = underwrite(d, p)
        return w['dscr_at_ltv'] >= d['loan']['dscr_min'] and w['cap'] >= d['market']['cap_rate'] and w['coc'] >= d['market'].get('coc_min', 0.06)
    if not ok(lo):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return int(lo // 5000 * 5000)


if __name__ == '__main__':
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    out, w = tests(d)
    verdict = 'KILL' if any(x['status'] == 'KILL' for x in out) else 'ASK' if any(x['status'] == 'ASK' for x in out) else 'KEEP'
    mp = max_price(d)
    print(f"{d.get('name', 'Deal')}: {d['units']} units at ${d['price']:,.0f}\n")
    for i, x in enumerate(out, 1):
        print(f"{i:>2}. [{x['status']:4}] {x['test']:22} {x['why']}" + (f"  ({x['kind']} {x['dollars']:+,.0f})" if x['dollars'] else ''))
    print(f"\nYour NOI ${w['noi']:,.0f}   loan ${w['loan']:,.0f}   cash in ${w['cash']:,.0f}")
    print(f"VERDICT: {verdict}" + {'KILL': ' at this price', 'ASK': ': worth the broker questions before a full underwrite', 'KEEP': ': underwrite it fully'}[verdict])
    print(f"Highest price that passes coverage, cap rate and cash-on-cash: ${mp:,.0f} ({mp / d['price'] - 1:+.0%} vs asking)" if mp else "No price in range passes all three: walk away or change the loan terms.")
    json.dump(dict(verdict=verdict, max_price=mp, tests=out, numbers=w), open('kill_screen.json', 'w'), indent=1)
