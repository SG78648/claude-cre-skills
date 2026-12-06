---
name: breakeven-frontier
description: For every loan rate and expense ratio, find the most vacancy an apartment deal can absorb before it fails the lender's coverage test, and draw the frontier. Use when the user wants to know how much cushion a deal really has.
---

# Breakeven frontier

A deal's margin of safety is a surface, not a number. For each rate and each expense ratio this solves, exactly, for the highest vacancy that still gives the required coverage. No simulation, no luck.

### Step 1: collect the deal
Loan, yearly rent, base vacancy, amortisation, required coverage (1.25 unless the lender says otherwise).
### Step 2: choose the grid
A rate range and step, an expense-ratio range and step. The example uses 5.5% to 8% in 0.05% steps and 38% to 54% in 0.1% steps: 8,211 combinations.
### Step 3: run `scripts/frontier.py deal.json`
Every cell: NOI = rent x (1 - (vacancy - base vacancy)) - rent x expenses >= coverage x debt service.
### Step 4: read the edges
Report the cushion at today's rate and the seller's expense ratio, then at a higher rate and a realistic expense ratio. Negative cells fail even at the base vacancy.
### Step 5: turn it into a decision
Tell the user which combination they would have to believe for the deal to work, and what to negotiate (price, loan size, rate) to widen the cushion.
