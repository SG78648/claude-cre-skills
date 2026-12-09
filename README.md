# Claude skills for apartment acquisition

Eight skills for Claude that turn public records and a deal's own numbers into answers. Each skill is a folder with a `SKILL.md` (the procedure Claude follows) and, where the work is arithmetic, a small Python script that does it exactly. 54 steps in total.

| Skill | What it does | Steps | Script |
|---|---|---|---|
| `seller-radar` | joins public-record signals to a county parcel file and ranks owners who may have a reason to sell | 7 | `seller_radar.py` |
| `owner-trace` | takes an LLC to the person behind it through the county record, the state filing and the deed | 6 | none (Claude researches, with sources) |
| `deal-monte-carlo` | runs 10,000 versions of a deal and reports how often it fails the lender's test | 6 | `monte_carlo.py` |
| `breakeven-frontier` | finds, for 8,211 rate and expense combinations, the most vacancy a deal can absorb | 5 | `frontier.py` |
| `om-forensics` | runs 32 cross-checks on an offering memo, rent roll and T-12, prices each flag and writes the broker questions | 8 | `check_om.py` |
| `offer-letter` | writes one-page letters that name the building and ask for ten minutes; turns a ranked list into every letter, the day-8 follow-ups and a mailing list | 7 | `merge_letters.py` |
| `owner-call` | prepares the first call to an owner: call brief, opening, eight questions, ten objection replies, score and follow-up | 8 | none (templates) |
| `deal-kill-screen` | 12 pass/ask/kill tests on a listing in ten minutes, the verdict, the highest price that passes and the broker email | 7 | `kill_screen.py` |

## Install (Claude Code)
Copy the folders in `skills/` into your Claude Code skills folder (`~/.claude/skills/` on macOS and Linux, `%USERPROFILE%\.claude\skills\` on Windows), then ask Claude to use one by name, for example "use seller-radar on this county". The scripts need Python 3; `deal-monte-carlo` and `breakeven-frontier` also need `numpy` (`pip install numpy`).

## What is real, and what is not
- `seller-radar` was checked against a real run on the City of Miami's building safety recertification records and Miami-Dade parcels: it reproduces the same 383 buildings with identical scores.
- `deal-monte-carlo` and `breakeven-frontier` use your assumptions. The example deal is an example, not a market.
- `deal-kill-screen`, `offer-letter` and `owner-call` ship with made-up examples; the kill screen's market and loan numbers are yours to set.
- `om-forensics` ships with a fictional memo whose errors were planted to test the checks. A flag means a number needs a source. The thresholds in the `market` block are placeholders: set them for your market.
- Public records can be out of date or wrong. Nothing here predicts whether anyone will sell, and none of it is investment, legal, tax or lending advice. Follow the rules for contacting people in your state, and stop when asked.

MIT licence.
