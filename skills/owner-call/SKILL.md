---
name: owner-call
description: Prepare and follow up the first phone call to an apartment owner (5+ units). Builds a one-page call brief from public records, a 20-second opening, eight discovery questions in order, replies to the ten most common objections, a motive/timeline/price/condition score after the call, and the follow-up plan with stop rules. Use after seller-radar or owner-trace, or when the user says "I'm about to call this owner".
---

# Owner call

The first call has one job: earn a second conversation. No price, no pressure, no pretending. The owner should finish the call feeling it was easy to talk to you.

### Step 1: collect what you know (public records only)
Building address, units, year built, the owner name as recorded and the person behind it (from owner-trace), years owned, last recorded sale price if public, the lender and loan date on the last mortgage if public, any open city item (inspection, violation, permit), and where the owner's mail goes. Mark each fact with its source. Never use or look up a home address, family details or anything private.

### Step 2: check you may call
- The number must come from the owner, a public business listing, or a service that follows do-not-call rules. Check the National Do Not Call Registry and the user's state rules before calling.
- Call between 9 am and 8 pm in the owner's time zone. No autodialer, no recorded message.
- If the owner asks you not to call again, log it and stop, for good.
If any of these is unclear, say so and stop before writing the script.

### Step 3: write the call brief
Fill `templates/call-brief.md`: three facts you know, one reason you are calling, the one thing you want (permission for a second conversation), and what you will not do on this call (name a price, mention their finances, argue).

### Step 4: write the opening (20 seconds)
Name, why you are calling about this building, permission to ask two questions. One version for the owner, one for a gatekeeper or manager. Example in `examples/brief_example.md`.

### Step 5: list the questions, in this order
1. How long have you owned it? 2. How is it running these days? 3. What takes most of your time with it? 4. What would you like the next two or three years to look like? 5. If you did sell, what would you do with the time or the money? 6. Is there a timing that would matter? 7. Is anyone else part of the decision? 8. Would it be all right if I sent you a short note and called back in a couple of weeks?
Debt, price and condition come only if the owner raises them.

### Step 6: prepare the objection replies
Use `templates/objections.md`. Adapt each reply to this building; keep every reply honest and short. Never claim to be a buyer you are not, never invent a deadline or another buyer.

### Step 7: after the call, score and log
Score 0-3 on each: Motive, Timeline, Price flexibility, Condition. 9-12 = hot (second call within 7 days), 5-8 = warm (note in 2 weeks, call in 30 days), 0-4 = cold (check in 90 days, or stop). Add a row to `templates/call-log.csv` with the date, outcome, score, exact words worth remembering, and the next step with its date.

### Step 8: follow up, then stop
A short thank-you note within a day, naming one thing the owner said. Follow the date in the log. Three unanswered attempts or any "no thanks" ends it.

Output, in this order: the call brief, the opening, the questions, the objection replies for this owner, and the empty log row ready to fill.
