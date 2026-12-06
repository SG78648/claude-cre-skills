# Claude skills for apartment acquisition

Six skills for Claude that turn public records and a deal's own numbers into answers. Each skill is a folder with a `SKILL.md` (the procedure Claude follows) and, where the work is arithmetic, a small Python script that does it exactly. 38 steps in total.

| Skill | What it does | Steps | Script |
|---|---|---|---|
| `seller-radar` | joins public-record signals to a county parcel file and ranks owners who may have a reason to sell | 7 | `seller_radar.py` |
| `owner-trace` | takes an LLC to the person behind it through the county record, the state filing and the deed | 6 | none (Claude researches, with sources) |
| `deal-monte-carlo` | runs 10,000 versions of a deal and reports how often it fails the lender's test | 6 | `monte_carlo.py` |
| `breakeven-frontier` | finds, for 8,211 rate and expense combinations, the most vacancy a deal can absorb | 5 | `frontier.py` |
| `om-forensics` | runs 32 cross-checks on an offering memo, rent roll and T-12 and prices each flag | 8 | `check_om.py` |
| `offer-letter` | writes a one-page letter that names the building and asks for ten minutes | 6 | none |

## Install (Claude Code)
Copy the folders in `skills/` into your Claude Code skills folder (`~/.claude/skills/` on macOS and Linux, `%USERPROFILE%\.claude\skills\` on Windows), then ask Claude to use one by name, for example "use seller-radar on this county". The scripts need Python 3 and `numpy` (`pip install numpy`).

## What is real, and what is not
- `seller-radar` was checked against a real run on the City of Miami's building safety recertification records and Miami-Dade parcels: it reproduces the same 383 buildings with identical scores.
- `deal-monte-carlo` and `breakeven-frontier` use your assumptions. The example deal is an example, not a market.
- `om-forensics` ships with a fictional memo whose errors were planted to test the checks. A flag means a number needs a source. The thresholds in the `market` block are placeholders: set them for your market.
- Public records can be out of date or wrong. Nothing here predicts whether anyone will sell, and none of it is investment, legal, tax or lending advice. Follow the rules for contacting people in your state, and stop when asked.

MIT licence.
