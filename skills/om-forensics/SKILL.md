---
name: om-forensics
description: Cross-check an apartment offering memorandum against itself and against market ranges: rent roll vs T-12 vs summary, expenses vs benchmarks, taxes vs the reassessed value, the pro forma vs actuals, and what it does to the loan and the price. Use when the user has an offering memo, rent roll and T-12 and wants the red flags.
---

# OM forensics

A flag means "this number needs a source". It does not mean the seller is lying. Show the dollars each flag moves, and keep the user's market ranges visible so they can change them.

### Step 1: collect the documents
Offering memo, rent roll (unit level if possible) and the 12-month operating statement.
### Step 2: extract the numbers into `om.json`
Follow `examples/sample_om.json`: property facts, unit mix, rent roll rows, monthly T-12 lines, expenses, pro forma and the loan. Copy numbers exactly; leave a field out rather than guess it, and list what you left out.
### Step 3: set the market block with the user
Expense ratio range, effective tax rate on the sale price, insurance, payroll and repairs per unit, management fee, reserves, cap rate, required coverage. These are the user's assumptions; ask for them, don't invent them.
### Step 4: run `scripts/check_om.py om.json`
It runs 32 cross-checks and writes `om_flags.json` and `broker_questions.md`. The checks cover (rent roll against itself, expenses against the market, the memo against its own arithmetic, and the effect on the loan and the price).
### Step 5: sort the flags by dollars
High severity first, then by NOI effect. Report the stated NOI, the normalised NOI and the effect on value at the user's cap rate.
### Step 6: check the worst three yourself
Open the pages they come from and confirm the numbers were extracted correctly before reporting them.
### Step 7: turn flags into questions
The script writes `broker_questions.md`: one plain question per flag (high severity first) and the list of documents that settle them. Edit it to the deal, keep it polite, and give it to the user as an email ready to send.
### Step 8: say what is not covered
Physical condition, legal and environmental issues, and anything not in the documents.

The example memo is fictional and its errors were planted to test the checks.
