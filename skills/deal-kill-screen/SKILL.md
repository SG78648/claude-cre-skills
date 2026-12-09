---
name: deal-kill-screen
description: Ten-minute screen of an apartment listing (5+ units) before a full underwrite. Runs 12 pass/ask/kill tests (real expenses, taxes after the sale, real cap rate, loan coverage, loan size, cash to close, cash-on-cash, break-even occupancy, price per unit, age), gives a verdict and the highest price that passes, and writes the broker questions. Use when the user pastes a listing, an offering memo summary or a broker email and asks "is this worth my time?"
---

# Deal kill screen

The goal is to say no fast, or to say "ask these questions first". It is not a valuation and never replaces a full underwrite, an inspection or a lender's quote.

### Step 1: pull the listing numbers
From whatever the user pasted, take: price, units, year built, average rent (or gross potential rent), occupancy, other income, the seller's total expenses, current property taxes, and the asking cap rate. Copy numbers exactly. If one is missing, leave it out and say so: the script uses the user's floor instead.

### Step 2: set the user's terms, once
Ask for, or confirm, the user's own numbers and save them in the `market` and `loan` blocks:
- expense floor as a share of income (45% is a common floor for older 5-50 unit buildings; the user decides);
- the effective property tax rate in their county, and whether the county reassesses on sale;
- reserves and day-one repairs per unit, closing costs;
- their market cap rate, cash-on-cash target and price-per-unit range;
- loan rate, amortisation, loan-to-value and the coverage the lender needs;
- cash available.
Never invent these. If the user has none, offer the example values and label every result "example assumptions".

### Step 3: write `deal.json` and run `scripts/kill_screen.py deal.json`
Follow `examples/listing_24_units.json`. The script runs 12 tests, prints PASS / ASK / KILL for each, the verdict and the highest price at which coverage, cap rate and cash-on-cash all pass.

### Step 4: read the verdict
- **KILL**: at this price and these terms the deal fails a hard test (coverage under 1.0, cash it cannot cover, a cap rate below the loan rate, negative cash flow, break-even above 90%). Say which test and what would have to change.
- **ASK**: nothing fails yet, but numbers need a source. Go to Step 5.
- **KEEP**: worth a full underwrite.

### Step 5: turn every ASK and KILL into one broker question
Plain words, one line each, naming the document you want: "Can you send the trailing 12 months? The summary shows expenses at 33% of income." Group them into one short email the user can send.

### Step 6: show the price that works
State the highest price that passes and the gap to asking, and say which assumption drives it most. Never present it as an offer: it is the price at which the user's own tests pass.

### Step 7: say what was not checked
Physical condition, rent roll quality, local rent levels, insurance quotes, zoning, environmental and legal issues.

Output, in this order: the verdict line, the 12-test table, the price that passes, the broker email, what was not checked.
