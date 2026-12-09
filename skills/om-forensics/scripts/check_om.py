#!/usr/bin/env python3
"""Cross-check an offering memorandum against itself and against market ranges you supply.

  python check_om.py om.json        -> prints every flag, the NOI each one moves, the value each one moves, and writes om_flags.json

om.json is what Claude extracts from the memo (see examples/sample_om.json and SKILL.md). Every check is plain arithmetic on numbers in the memo;
the `market` block holds YOUR assumptions (thresholds, benchmarks), so change it to your market before you trust a flag.
A flag means "this number needs a source", not "the seller is lying".
"""
import json, statistics, sys
CHECKS = []


def check(fn):
    CHECKS.append(fn)
    return fn


def flag(cid, msg, noi=0.0, sev='review'):
    """noi: yearly NOI the flag removes (negative) or adds (positive) if the number were normalised."""
    return dict(id=cid, message=msg, noi_impact=round(noi), severity=sev)


def pay_yearly(loan):
    m = loan['rate'] / 12
    return loan['amount'] * m / (1 - (1 + m) ** -(12 * loan['amort_years'])) * 12


def totals(om):
    t12 = om['t12']; mo = t12['months']
    s = lambda k: sum(x.get(k, 0) for x in mo)
    gpr, vac, con, bad, oth, col = s('gpr'), s('vacancy_loss'), s('concessions'), s('bad_debt'), s('other_income'), s('collected')
    egi = gpr - vac - con - bad + oth
    exp = sum(t12['expenses'].values())
    return dict(gpr=gpr, vac=vac, con=con, bad=bad, oth=oth, col=col, egi=egi, exp=exp, noi=egi - exp)


# ------------------------------------------------------------ rent roll against itself
@check
def units_add_up(om):
    n = sum(t['units'] for t in om['unit_mix'])
    if n != om['property']['units']:
        return flag('units_add_up', f"unit mix adds to {n} units, the memo says {om['property']['units']}", sev='high')


@check
def detail_count(om):
    rr = om.get('rent_roll')
    if rr and len(rr) != om['property']['units']:
        return flag('detail_count', f"rent roll lists {len(rr)} units, the memo says {om['property']['units']}", sev='high')


@check
def detail_vs_summary(om):
    rr = om.get('rent_roll')
    if not rr:
        return
    out = []
    for t in om['unit_mix']:
        rents = [u['rent'] for u in rr if u['type'] == t['type'] and u.get('status') == 'occupied']
        if rents and abs(statistics.mean(rents) / t['avg_rent'] - 1) > 0.02:
            out.append(f"{t['type']}: summary says ${t['avg_rent']:,}, the rent roll averages ${statistics.mean(rents):,.0f}")
    if out:
        return flag('detail_vs_summary', 'average rents differ between summary and rent roll: ' + '; '.join(out))


@check
def occupancy_vs_t12(om):
    occ = sum(t.get('occupied', t['units']) for t in om['unit_mix']); n = sum(t['units'] for t in om['unit_mix'])
    phys = 1 - occ / n
    tv = totals(om)
    t12v = tv['vac'] / tv['gpr']
    if abs(phys - t12v) > 0.02:
        return flag('occupancy_vs_t12', f"the rent roll shows {phys:.1%} of units empty, the T-12 books {t12v:.1%} vacancy", noi=-(phys - t12v) * tv['gpr'], sev='high')


@check
def gpr_vs_unit_mix(om):
    mix = sum(t['units'] * t['avg_rent'] for t in om['unit_mix']) * 12
    g = totals(om)['gpr']
    if abs(g / mix - 1) > 0.03:
        return flag('gpr_vs_unit_mix', f"unit mix x rent x 12 = ${mix:,.0f}, the T-12 gross potential rent is ${g:,.0f}")


@check
def collected_vs_billed(om):
    t = totals(om)
    billed = t['gpr'] - t['vac'] - t['con'] - t['bad']
    if t['col'] and t['col'] < 0.96 * billed:
        return flag('collected_vs_billed', f"cash collected (${t['col']:,.0f}) is {1 - t['col'] / billed:.1%} below billed rent (${billed:,.0f}): hidden delinquency", noi=t['col'] - billed, sev='high')


@check
def concessions_hidden(om):
    rr = om.get('rent_roll')
    if not rr:
        return
    c = sum(u.get('concession_monthly', 0) for u in rr) * 12
    if c > 1.25 * totals(om)['con'] + 1000:
        return flag('concessions_hidden', f"rent roll concessions run ${c:,.0f} a year, the T-12 shows ${totals(om)['con']:,.0f}", noi=-(c - totals(om)['con']))


@check
def lease_cliff(om):
    rr = om.get('rent_roll')
    if not rr:
        return
    ends = [u['lease_end'] for u in rr if u.get('lease_end') and u.get('status') == 'occupied']
    if ends:
        top = max(set(ends), key=ends.count)
        if ends.count(top) / len(ends) > 0.30:
            return flag('lease_cliff', f"{ends.count(top) / len(ends):.0%} of leases end in {top}")


@check
def month_to_month(om):
    rr = om.get('rent_roll')
    if rr:
        mtm = [u for u in rr if u.get('lease_end') == 'MTM']
        if len(mtm) / len(rr) > om['market'].get('mtm_max', 0.15):
            return flag('month_to_month', f"{len(mtm) / len(rr):.0%} of units are month-to-month")


@check
def odd_months(om):
    c = [m['collected'] for m in om['t12']['months'] if m.get('collected')]
    if len(c) >= 6:
        med = statistics.median(c)
        bad = [m['month'] for m in om['t12']['months'] if m.get('collected') and abs(m['collected'] / med - 1) > 0.12]
        if bad:
            return flag('odd_months', f"collections move more than 12% from the median in {', '.join(bad)}")


@check
def twelve_months(om):
    if len(om['t12']['months']) != 12:
        return flag('twelve_months', f"the T-12 has {len(om['t12']['months'])} months", sev='high')


@check
def other_income(om):
    t = totals(om)
    if t['oth'] / t['egi'] > om['market'].get('other_income_max', 0.06):
        return flag('other_income', f"other income is {t['oth'] / t['egi']:.1%} of revenue", noi=-(t['oth'] - om['market'].get('other_income_max', 0.06) * t['egi']))


@check
def sqft_consistent(om):
    p, mix = om['property'], sum(t['units'] * t['sqft'] for t in om['unit_mix'])
    if p.get('sqft_total') and abs(mix / p['sqft_total'] - 1) > 0.03:
        return flag('sqft_consistent', f"unit mix square feet add to {mix:,}, the memo says {p['sqft_total']:,}")


@check
def rent_per_sf(om):
    lo, hi = om['market'].get('rent_per_sf', [0, 99])
    out = [f"{t['type']} ${t['avg_rent'] / t['sqft']:.2f}/sf" for t in om['unit_mix'] if not lo <= t['avg_rent'] / t['sqft'] <= hi]
    if out:
        return flag('rent_per_sf', f"rent per square foot outside your market range (${lo}-${hi}): " + ', '.join(out))


# ------------------------------------------------------------ expenses against the market
def _exp(om, k):
    return om['t12']['expenses'].get(k, 0)


@check
def expense_ratio(om):
    t = totals(om); lo, hi = om['market']['expense_ratio']
    r = t['exp'] / t['egi']
    if r < lo:
        return flag('expense_ratio', f"expenses are {r:.1%} of revenue; your market range starts at {lo:.0%}", noi=-(lo * t['egi'] - t['exp']), sev='high')


@check
def property_tax(om):
    p, mk = om['property'], om['market']
    re = p['price'] * mk['tax_rate_effective']
    if _exp(om, 'property_taxes') < 0.95 * re:
        return flag('property_tax', f"taxes are ${_exp(om, 'property_taxes'):,}; at the sale price and a {mk['tax_rate_effective']:.1%} effective rate they would be ${re:,.0f}", noi=-(re - _exp(om, 'property_taxes')), sev='high')


@check
def insurance(om):
    lo = om['market']['insurance_per_unit'][0] * om['property']['units']
    if _exp(om, 'insurance') < lo:
        return flag('insurance', f"insurance ${_exp(om, 'insurance'):,} is under ${lo:,.0f} (your per-unit floor)", noi=-(lo - _exp(om, 'insurance')))


@check
def payroll(om):
    lo = om['market']['payroll_per_unit'][0] * om['property']['units']
    if _exp(om, 'payroll') < lo:
        return flag('payroll', f"payroll ${_exp(om, 'payroll'):,} is under ${lo:,.0f}", noi=-(lo - _exp(om, 'payroll')))


@check
def repairs(om):
    lo = om['market']['repairs_per_unit'][0] * om['property']['units']
    if _exp(om, 'repairs_maintenance') < lo:
        return flag('repairs', f"repairs and maintenance ${_exp(om, 'repairs_maintenance'):,} is under ${lo:,.0f}", noi=-(lo - _exp(om, 'repairs_maintenance')))


@check
def management_fee(om):
    t = totals(om); lo = om['market']['mgmt_fee_pct'][0]
    if _exp(om, 'management_fee') < lo * t['egi'] * 0.95:
        return flag('management_fee', f"management fee ${_exp(om, 'management_fee'):,}; a third-party manager at {lo:.0%} costs ${lo * t['egi']:,.0f}", noi=-(lo * t['egi'] - _exp(om, 'management_fee')), sev='high')


@check
def reserves(om):
    lo = om['market']['reserves_per_unit'] * om['property']['units']
    if _exp(om, 'reserves') < lo:
        return flag('reserves', f"replacement reserves ${_exp(om, 'reserves'):,}; a lender will underwrite ${lo:,.0f}", noi=-(lo - _exp(om, 'reserves')))


@check
def utilities(om):
    u = _exp(om, 'utilities'); rec = om['t12'].get('utility_recovery', 0)
    if rec and rec > u:
        return flag('utilities', f"utility recovery (${rec:,}) is larger than utility cost (${u:,})", noi=-(rec - u))


@check
def missing_lines(om):
    miss = [k for k in ('marketing', 'admin', 'contract_services') if not _exp(om, k)]
    if miss:
        return flag('missing_lines', 'no cost booked for: ' + ', '.join(miss))


# ------------------------------------------------------------ the memo against its own arithmetic
@check
def noi_adds_up(om):
    t = totals(om); s = om['t12'].get('stated_noi')
    if s and abs(t['noi'] / s - 1) > 0.01:
        return flag('noi_adds_up', f"the T-12 lines give NOI ${t['noi']:,.0f}, the memo says ${s:,.0f}", noi=t['noi'] - s, sev='high')


@check
def cap_rate_adds_up(om):
    p = om['property']
    if p.get('stated_cap_rate') and abs(p['stated_noi'] / p['price'] - p['stated_cap_rate']) > 0.0015:
        return flag('cap_rate_adds_up', f"${p['stated_noi']:,} / ${p['price']:,} is {p['stated_noi'] / p['price']:.2%}, the memo says {p['stated_cap_rate']:.2%}")


@check
def price_per_unit(om):
    lo, hi = om['market'].get('price_per_unit', [0, 10 ** 9]); ppu = om['property']['price'] / om['property']['units']
    if not lo <= ppu <= hi:
        return flag('price_per_unit', f"${ppu:,.0f} a unit is outside your range (${lo:,}-${hi:,})")


@check
def pro_forma_growth(om):
    pf = om.get('pro_forma')
    if pf and pf['noi_year1'] / om['property']['stated_noi'] - 1 > 0.10:
        return flag('pro_forma_growth', f"year-1 pro forma NOI is {pf['noi_year1'] / om['property']['stated_noi'] - 1:.0%} above the stated NOI")


@check
def pro_forma_rent(om):
    pf = om.get('pro_forma')
    if pf and pf['rent_growth'] > om['market'].get('rent_growth_max', 0.04):
        return flag('pro_forma_rent', f"pro forma assumes {pf['rent_growth']:.0%} yearly rent growth")


@check
def pro_forma_vacancy(om):
    pf = om.get('pro_forma'); t = totals(om)
    if pf and pf['vacancy'] < t['vac'] / t['gpr'] - 0.005:
        return flag('pro_forma_vacancy', f"pro forma vacancy {pf['vacancy']:.1%} is below the T-12's {t['vac'] / t['gpr']:.1%}")


@check
def pro_forma_expenses(om):
    pf = om.get('pro_forma')
    if pf and pf['expense_growth'] < om['market'].get('expense_growth_min', 0.025):
        return flag('pro_forma_expenses', f"pro forma expenses grow {pf['expense_growth']:.1%} a year, below your {om['market'].get('expense_growth_min', 0.025):.1%} floor")


# ------------------------------------------------------------ what it does to the loan and the price
def normalised_noi(om, flags):
    return om['property']['stated_noi'] + sum(f['noi_impact'] for f in flags)


def dscr_checks(om, flags):
    loan = om.get('loan'); out = []
    if not loan:
        return out
    pay = pay_yearly(loan); n = normalised_noi(om, flags); s = om['property']['stated_noi']
    need = om['market'].get('dscr_required', 1.25)
    if s / pay >= need > n / pay:
        out.append(flag('dscr_flips', f"coverage is {s / pay:.2f} on the stated NOI and {n / pay:.2f} on the normalised NOI; the lender needs {need}", sev='high'))
    if n / loan['amount'] < om['market'].get('debt_yield_min', 0.08) <= s / loan['amount']:
        out.append(flag('debt_yield_flips', f"debt yield falls from {s / loan['amount']:.1%} to {n / loan['amount']:.1%}"))
    return out


def run(om):
    flags = []
    for fn in CHECKS:
        r = fn(om)
        if r:
            flags.append(r)
    # the expense-ratio flag is the sum of the line items below it: keep the message, but never count its dollars twice
    lines = {'property_tax', 'insurance', 'payroll', 'repairs', 'management_fee', 'reserves', 'utilities'}
    if any(f['id'] in lines for f in flags):
        for f in flags:
            if f['id'] == 'expense_ratio':
                f['message'] += ' (the line items below already carry these dollars)'; f['noi_impact'] = 0
    flags += dscr_checks(om, flags)
    return flags


# ------------------------------------------------------------ one plain question per flag, with the document that settles it
QUESTIONS = {
    'units_add_up': ("The unit mix and the unit count don't match. Which is right?", 'a current rent roll'),
    'detail_count': ("The rent roll lists a different number of units than the memo. Can you confirm the count?", 'a current rent roll'),
    'detail_vs_summary': ("The average rents in the summary are higher than the rent roll's. Which rents are in place today?", 'a current rent roll with lease dates'),
    'occupancy_vs_t12': ("The rent roll shows more empty units than the T-12's vacancy. What is occupancy today, and why are units empty?", 'a current rent roll and the last 3 months of collections'),
    'gpr_vs_unit_mix': ("Gross potential rent doesn't match the unit mix. How is it calculated?", 'the T-12 rent lines'),
    'collected_vs_billed': ("Collections run below billed rent. How much is delinquent, and how old is it?", 'an aged delinquency report'),
    'concessions_hidden': ("The rent roll carries more concessions than the T-12. Which units have them, and until when?", 'a concession schedule'),
    'lease_cliff': ("Many leases end in the same month. What is the renewal plan?", 'a lease expiration schedule'),
    'month_to_month': ("A large share of units are month-to-month. Is that by choice?", 'a current rent roll'),
    'odd_months': ("Collections jump in some months. What happened in those months?", 'monthly bank deposits for those months'),
    'twelve_months': ("The T-12 doesn't have twelve months. Can you send the full year?", 'a full trailing-12 statement'),
    'other_income': ("Other income is a large share of revenue. What is in it, and is it recurring?", 'an other-income breakdown'),
    'sqft_consistent': ("The square footage doesn't add up. Which figure is right?", 'unit floor plans or the appraisal'),
    'rent_per_sf': ("Rent per square foot sits outside the market range. How do these rents compare to nearby buildings?", 'a rent survey'),
    'expense_ratio': ("Expenses look low for a building this age. Are any costs paid outside the property's books?", 'the general ledger'),
    'property_tax': ("Taxes are based on the old assessment. Has the county been asked what it will be after the sale?", 'the latest tax bill and assessment notice'),
    'insurance': ("Insurance is below today's quotes. When does the policy renew, and at what premium?", 'the current policy declarations page'),
    'payroll': ("Payroll looks low. Who does the on-site work, and are they paid by the property?", 'payroll records'),
    'repairs': ("Repairs look low. Has maintenance been deferred?", 'two years of repair invoices'),
    'management_fee': ("No management fee is booked. Does the owner manage it?", 'the management agreement, if any'),
    'reserves': ("No reserves are booked. What capital work was done in the last three years?", 'a capital expenditure history'),
    'utilities': ("Utility recovery is larger than the utility cost. How is billback calculated?", 'utility bills and the billback ledger'),
    'missing_lines': ("Some normal costs have no line. Where are they paid?", 'the general ledger'),
    'noi_adds_up': ("The T-12 lines don't add up to the stated NOI. What explains the difference?", 'the T-12 in Excel'),
    'cap_rate_adds_up': ("The cap rate doesn't match price and NOI. Which NOI is it based on?", "the broker's cap rate math"),
    'price_per_unit': ("The price per unit is outside comparable sales. Which sales support it?", 'the sales comparables'),
    'pro_forma_growth': ("The pro forma NOI is well above actuals. What has to happen to get there?", 'the pro forma assumptions'),
    'pro_forma_rent': ("The pro forma rent growth is high. Which nearby rents support it?", 'a rent survey'),
    'pro_forma_vacancy': ("Pro forma vacancy is below actual vacancy. Why would it improve?", 'occupancy history'),
    'pro_forma_expenses': ("Pro forma expense growth is low. Why would costs rise that slowly?", 'the pro forma assumptions'),
    'dscr_flips': ("On normalised numbers the loan no longer covers. Has a lender quoted this deal?", 'any lender term sheet'),
    'debt_yield_flips': ("On normalised numbers the debt yield is below most lenders' floor. Has a lender quoted this deal?", 'any lender term sheet'),
}


def broker_email(om, flags):
    order = sorted(flags, key=lambda f: (f['severity'] != 'high', f['noi_impact']))
    lines = [f"Subject: {om['property'].get('name', 'the property')}: questions before we underwrite", '',
             'Hi, thank you for the package. Before we underwrite, could you help with these?', '']
    docs = []
    for i, f in enumerate(order, 1):
        q, doc = QUESTIONS.get(f['id'], (f['message'], 'the source document'))
        lines.append(f"{i}. {q}")
        if doc not in docs:
            docs.append(doc)
    lines += ['', 'Documents that would answer most of these:'] + [f"- {d}" for d in docs] + ['', 'Thank you,']
    return '\n'.join(lines)


if __name__ == '__main__':
    om = json.load(open(sys.argv[1], encoding='utf-8'))
    flags = run(om)
    cap = om['market']['cap_rate']; stated = om['property']['stated_noi']
    n_checks = len(CHECKS) + 2
    print(f"{n_checks} cross-checks run, {len(flags)} flagged\n")
    for f in sorted(flags, key=lambda x: x['noi_impact']):
        v = f['noi_impact'] / cap
        print(f"[{f['severity'].upper():6}] {f['id']:18} {f['message']}" + (f"\n         NOI {f['noi_impact']:+,.0f} a year = value {v:+,.0f} at a {cap:.1%} cap" if f['noi_impact'] else ''))
    tot = sum(f['noi_impact'] for f in flags)
    print(f"\nstated NOI ${stated:,.0f} -> normalised ${stated + tot:,.0f} ({tot:+,.0f}); value at a {cap:.1%} cap moves {tot / cap:+,.0f}")
    open('broker_questions.md', 'w', encoding='utf-8').write(broker_email(om, flags) + '\n')
    print('broker_questions.md written: one question per flag, high severity first')
    json.dump(dict(checks_run=n_checks, flags=flags, stated_noi=stated, normalised_noi=stated + tot, value_effect=tot / cap), open('om_flags.json', 'w'), indent=1)
