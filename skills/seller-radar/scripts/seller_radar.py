#!/usr/bin/env python3
"""Seller radar: rank apartment owners who may have a reason to sell, from public records.

  python seller_radar.py config.json            -> ranked.csv (and prints the funnel)

Inputs are plain CSV (or JSON list) files named in the config. Nothing here reads private data, and a score is a ranking of public-record signals,
not a prediction that anyone will sell.

The seven steps (the SKILL.md explains each):
  1 load the signal records        2 keep those still open        3 join to the parcel file by parcel id
  4 drop public/institutional owners and keep the unit range    5 score six signals    6 sort    7 write the ranked list
"""
import csv, datetime, json, re, sys, collections, pathlib


def load(path):
    p = pathlib.Path(path)
    if p.suffix.lower() == '.json':
        d = json.load(open(p, encoding='utf-8'))
        return list(d.values()) if isinstance(d, dict) else d
    with open(p, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def num(x, default=0):
    try:
        return float(str(x).replace(',', '').replace('$', ''))
    except (TypeError, ValueError):
        return default


def run(cfg):
    now = cfg.get('now_year', datetime.date.today().year)
    S, P, SA, F, W = cfg['signals'], cfg['parcels'], cfg.get('sales'), cfg['filters'], cfg['weights']
    funnel = collections.OrderedDict()

    # 1 + 2: records, and which parcels still have an open item (nothing later has been approved)
    recs = load(S['file']); funnel['records loaded'] = len(recs)
    # a record is open if it is still pending and nothing LATER has been approved for the same building (building_id is optional)
    by_building = collections.defaultdict(list)
    for r in recs:
        by_building[(str(r[S['parcel_id']]).strip(), str(r.get(S.get('building_id', ''), '')))].append(r)
    open_items = collections.defaultdict(list)
    for (pid, _b), rs in by_building.items():
        done = max([int(num(r[S['due_year']])) for r in rs if r[S['status']] != S['open_value']] or [0])
        open_items[pid] += [r for r in rs if r[S['status']] == S['open_value'] and int(num(r[S['due_year']])) > done]
    open_items = {k: v for k, v in open_items.items() if v}
    funnel['parcels with an item still open'] = len(open_items)

    # 3: join to the parcel file
    parcels = {str(p[P['parcel_id']]).strip(): p for p in load(P['file'])}
    sales = collections.defaultdict(list)
    if SA:
        for s in load(SA['file']):
            if num(s[SA['price']]) > SA.get('min_price', 10000):
                sales[str(s[SA['parcel_id']]).strip()].append((datetime.datetime.strptime(s[SA['date']], SA['date_format']), num(s[SA['price']])))
    joined = {pid: parcels[pid] for pid in open_items if pid in parcels}
    funnel['matched to a parcel'] = len(joined)

    # 4: owners and size
    bad = re.compile(F['exclude_owner_regex'], re.I)
    keep, owner_count = {}, collections.Counter()
    portfolio = json.load(open(P['portfolio_file'], encoding='utf-8')) if P.get('portfolio_file') else None   # optional: owner name -> [parcels owned, ...] for the whole county
    for pid, p in parcels.items():
        owner_count[(p[P['owner1']] or '').strip().upper()] += 1
    for pid, p in joined.items():
        owner = ' '.join(x for x in (p.get(P['owner1']), p.get(P.get('owner2', ''), '')) if x)
        units = int(num(p[P['units']]))
        if bad.search(owner) or not F['units_min'] <= units <= F['units_max']:
            continue
        keep[pid] = (p, owner, units)
    funnel[f"private owners, {F['units_min']}-{F['units_max']} units (before permit check)"] = len(keep)

    # 5: score
    out = []
    waiting = set(S.get('owner_side_statuses', []))
    for pid, (p, owner, units) in keep.items():
        rs = open_items[pid]
        newest = max(rs, key=lambda r: num(r.get(S.get('status_date', ''), 0)))
        if newest.get(S.get('plan_status', ''), '') in S.get('drop_if_plan_status', []):
            continue                                              # e.g. a permit already marked Final: the work is done
        due = min(int(num(r[S['due_year']])) for r in rs)
        latest = max(rs, key=lambda r: num(r.get(S.get('status_date', ''), 0)))
        status = latest.get(S.get('plan_status', ''), '')
        pts = {}
        pts['overdue'] = min(W['overdue_cap'], max(0, now - due) * W['overdue_per_year'])
        pts['owner_must_act'] = W['must_act'] if status in waiting else W['must_act_else']
        sl = sorted(sales.get(pid, []))
        held = now - sl[-1][0].year if sl else None
        tiers = W['held_tiers']                                  # [[min_years, points], ...] high to low
        pts['long_hold'] = W['no_sale_points'] if held is None else next((pt for yrs, pt in tiers if held >= yrs), 0)
        key = (p[P['owner1']] or '').strip()
        n = portfolio.get(key, [1])[0] if portfolio is not None else owner_count[key.upper()]
        pts['small_owner'] = W['small_owner'] if n <= 2 else W['mid_owner'] if n <= 5 else 0
        st = (p.get(P['mail_state']) or '').strip(); city = (p.get(P['mail_city']) or '').upper()
        local = P.get('local_cities', [])
        pts['lives_away'] = 0 if not st else W['out_of_state'] if st != P['local_state'] else (W['other_city'] if not any(c in city for c in local) else 0)
        pts['trust_estate'] = W['trust_estate'] if re.search(r'\b(TRS?|TRUST|EST OF|LE|REM)\b', owner.upper()) else 0
        if sl and sl[-1][0].year >= due and held is not None and held < 3:
            pts['recent_buyer'] = W['recent_buyer']              # negative: they just bought, after the problem started
        out.append(dict(parcel_id=pid, address=p.get(P.get('address', ''), ''), units=units, owner=owner, mail_state=st, due_year=due, plan_status=status,
                        last_sale_year=sl[-1][0].year if sl else '', score=max(0, sum(pts.values())), **{k: v for k, v in pts.items()}))
    funnel['after dropping permits already marked done'] = len(out)
    out.sort(key=lambda r: (-r['score'], -r['units']))
    for i, r in enumerate(out, 1):
        r['rank'] = i
    return out, funnel


if __name__ == '__main__':
    cfg = json.load(open(sys.argv[1], encoding='utf-8'))
    rows, funnel = run(cfg)
    for k, v in funnel.items():
        print(f'{v:>8,}  {k}')
    dest = pathlib.Path(cfg.get('output', 'ranked.csv'))
    if rows:
        keys = ['rank', 'score', 'parcel_id', 'address', 'units', 'owner', 'mail_state', 'due_year', 'plan_status', 'last_sale_year', 'overdue', 'owner_must_act', 'long_hold', 'small_owner', 'lives_away', 'trust_estate', 'recent_buyer']
        with open(dest, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, keys, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    print(f'{len(rows):>8,}  written to {dest}')
