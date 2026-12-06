---
name: owner-trace
description: Trace an apartment building's owner of record (usually an LLC) to the person who decides, using the county record, the state business filing and the recorded deed and mortgage. Use when the user has a property address and an LLC name and wants to know who to write to.
---

# Owner trace

Goes from a company name to the most likely decision-maker through three public records, with a source for every fact. Never invent a person or a connection. Never look up home addresses or personal phone numbers.

## Input
A property address, the owner name on the county record, and the owner's mailing address.

### Step 1: read the county record
Note the owner name exactly as written, the mailing address, the parcel id and the year built. Quote them.
### Step 2: find the company in the state business search
Search the state where the company was formed (often Delaware or Wyoming as well as the property's state). Record status, formation date, registered agent, managers or members, principal office and the latest annual report. Link the filing.
### Step 3: separate the agent from the owner
Registered agents (CT Corporation, Northwest, local lawyers) accept mail for thousands of companies. They are almost never the decision-maker. Set them aside and look at managers, members and officers.
### Step 4: find the other companies at the same address or with the same manager
This shows whether the building belongs to a bigger portfolio. List them with links.
### Step 5: read the recorded deed and mortgage
At the county recorder, find the latest deed and mortgage for the property. Note who signed for the company, their title and the lender.
### Step 6: name the most likely decision-maker
Give one name, a confidence (high, medium, low) and the two or three facts that support it. If the records disagree, say so and stop there.

## Output
A short table: fact, source link, what it shows. Then the name and the confidence. Remind the user that the person may have no say, and to stop contacting anyone who asks.
