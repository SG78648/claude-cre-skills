---
name: deal-monte-carlo
description: Run thousands of random versions of an apartment deal (rate, vacancy, expenses, rent growth, expense growth, exit cap) and report how often it fails the lender's coverage test and how often the investor loses money. Use when the user has one deal and wants to know what could break it.
---

# Deal Monte Carlo

The base case is one point in a cloud of possible futures. This skill draws 10,000 points from ranges the user chooses and re-runs the whole deal for each. The result is only as good as the ranges, so make the user own them.

### Step 1: collect the deal
Price, loan amount, rate, amortisation, yearly rent, base NOI, base vacancy, hold period. Confirm each number back to the user.
### Step 2: set a range for every input
For rate, vacancy, expense ratio, rent growth, expense growth and exit cap ask for a low, a most-likely and a high. Offer the defaults in `examples/example_deal.json` only as a starting point, and label them as assumptions.
### Step 3: write the deal file
Copy `examples/example_deal.json`, replace the numbers, keep the seed so the run is repeatable.
### Step 4: run `scripts/monte_carlo.py deal.json`
It draws the runs, computes year-1 coverage and the multi-year IRR for each, and prints the summary.
### Step 5: read the tail, not the average
Report the base coverage, the average, the share of runs below the lender's test, the share below 1.0, and the share of failures that need two or more causes at once. Report the share of runs with a negative IRR.
### Step 6: say what it is not
It is not a forecast. Change a range and run it again; show the user how the answer moves.
