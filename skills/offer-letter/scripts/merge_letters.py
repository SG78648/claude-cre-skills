#!/usr/bin/env python3
"""Turn seller-radar's ranked.csv into printable letters, one page each, plus the day-8 follow-up notes and a mailing list.
  python merge_letters.py ranked.csv sender.json [--top 50]   -> letters.html, followups.html, mailing_list.csv

The letter version is chosen from the signals in each row (estate or trust first, then an open city item, out-of-state owner,
long hold, otherwise a plain letter). Every letter names the building, gives one plain reason, asks for ten minutes and offers an easy exit.
Read every letter before you mail it. Standard library only.
"""
import csv
import datetime
import html
import json
import sys


def num(x):
    try:
        return float(x or 0)
    except ValueError:
        return 0.0


def pick(r, now):
    """(version, reason sentence) for one row"""
    held = now - int(num(r.get('last_sale_year'))) if num(r.get('last_sale_year')) else None
    if num(r.get('trust_estate')) > 0:
        return 'estate', ("I understand buildings held in a trust or an estate can bring decisions nobody planned for. "
                          "If it would ever help to talk through options, with no timeline at all, I'd be glad to listen.")
    if num(r.get('owner_must_act')) > 0 or num(r.get('overdue')) > 0:
        return 'city', ("The city's public records show the building's safety recertification is still open. "
                        "Some owners would rather hand a project like that to a buyer who takes it on, and I do that.")
    if num(r.get('lives_away')) > 0:
        return 'away', ("Owning a building from another city takes real work. "
                        "If you have ever thought about handing it on, I'd like to be the first person you call.")
    if held and held >= 10:
        return 'held', (f"You have owned it for about {held} years, longer than most. "
                        "If you are thinking about what comes next for it, I'd value a short conversation.")
    return 'plain', "I buy and look after small apartment buildings in the area, and yours is one I would be proud to own."


def greeting(r):
    name = (r.get('contact_name') or '').strip()
    return f"Dear {html.escape(name)}," if name else f"Dear owner of {html.escape(r.get('address', 'the building'))},"


CSS = """@page{size:letter;margin:0.9in}body{font-family:Georgia,serif;font-size:12pt;line-height:1.55;color:#111}
.l{page-break-after:always}.l:last-child{page-break-after:auto}.d{margin-bottom:28px}.to{margin-bottom:22px}.sig{margin-top:26px}
.meta{font-family:Arial,sans-serif;font-size:8pt;color:#888;margin-top:40px}"""


def letter(r, s, version, reason, today):
    units = int(num(r.get('units')))
    unit_txt = f", your {units}-unit building" if units else ''
    to = html.escape(r.get('mail_address') or f"{r.get('owner', '')}")
    return f"""<div class="l"><div class="d">{today}</div><div class="to">{to}</div>
<p>{greeting(r)}</p>
<p>I'm writing about {html.escape(r.get('address', ''))}{unit_txt}.</p>
<p>{reason} {html.escape(s['about'])}</p>
<p>Would you have ten minutes for a call this week? You can reach me at {html.escape(s['phone'])} or {html.escape(s['email'])}. If not, no problem at all, and I won't write again.</p>
<div class="sig">Kind regards,<br>{html.escape(s['name'])}{('<br>' + html.escape(s['company'])) if s.get('company') else ''}</div>
<div class="meta">rank {r.get('rank', '')} &middot; version: {version}</div></div>"""


def followup(r, s, today):
    return f"""<div class="l"><div class="d">{today}</div>
<p>{greeting(r)}</p>
<p>I wrote last week about {html.escape(r.get('address', ''))}. No pressure at all. If a short call would be useful, I'm at {html.escape(s['phone'])}. If not, I'll leave it there.</p>
<p>Thank you,<br>{html.escape(s['name'])}</p></div>"""


if __name__ == '__main__':
    rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
    s = json.load(open(sys.argv[2], encoding='utf-8'))
    top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 50
    skip = set(x.strip().upper() for x in s.get('do_not_mail', []))
    rows = [r for r in rows if r.get('owner', '').strip().upper() not in skip and r.get('address', '').strip().upper() not in skip][:top]
    now = datetime.date.today()
    fmt = lambda d: f'{d:%B} {d.day}, {d.year}'
    today, later = fmt(now), fmt(now + datetime.timedelta(days=8))
    counts, L, F = {}, [], []
    for r in rows:
        v, reason = pick(r, now.year)
        counts[v] = counts.get(v, 0) + 1
        L.append(letter(r, s, v, reason, today))
        F.append(followup(r, s, later))
    for name, body in (('letters.html', L), ('followups.html', F)):
        open(name, 'w', encoding='utf-8').write(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>' + ''.join(body))
    with open('mailing_list.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['rank', 'owner', 'contact_name', 'mail_address', 'building', 'version', 'letter_date', 'followup_date', 'reply', 'stop'])
        for r in rows:
            w.writerow([r.get('rank'), r.get('owner'), r.get('contact_name', ''), r.get('mail_address', ''), r.get('address'), pick(r, now.year)[0], today, later, '', ''])
    print(f"{len(rows)} letters, {len(rows)} follow-ups. Versions: " + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())))
    missing = sum(1 for r in rows if not r.get('mail_address'))
    if missing:
        print(f"{missing} rows have no mail_address column: add the owner's mailing address from the parcel file before printing.")
