---
name: offer-letter
description: Write one-page letters to apartment owners (5+ units) that name the building, give one plain reason for writing and ask for a ten-minute call, plus the day-8 follow-up and a mailing list. For one owner, writes it by hand; for a ranked list from seller-radar, runs scripts/merge_letters.py to produce every letter, chosen by each owner's signal. Use after seller-radar or owner-trace when the user wants outreach that gets read.
---

# Offer letter

One letter per building. Under 170 words. Warm, plain and respectful. No price, no "cash fast", no "motivated", no deadlines.

### Step 1: collect the facts
Owner name as recorded, and the person behind it if owner-trace found one (never guessed). Building address, units, the one public-record reason, the sender's one-line background, phone and email. The owner's **business** mailing address from the parcel file, never a home address you looked up.

### Step 2: choose the version by signal (one reason per letter)
| Signal in the row | Version | The reason sentence |
|---|---|---|
| Trust or estate in the name | estate | gentle, no timeline, "talk through options" |
| City item open or overdue | city | the record shows it is open; some owners would rather hand that project to a buyer |
| Mailing address in another state | away | owning from another city takes work |
| Held 10+ years | held | owned it longer than most; what comes next |
| none of these | plain | why you would be proud to own it |
Never suggest you know their finances, never use a lien or a court case as the reason.

### Step 3: name the building in the first sentence
"I'm writing about 418 Sample Street, your 24-unit building." Not "your property".

### Step 4: ask for one small thing, with an easy exit
A ten-minute call this week. "If not, no problem at all, and I won't write again."

### Step 5: for a list, run the merge
Add `contact_name` and `mail_address` columns to seller-radar's `ranked.csv` (from owner-trace and the parcel file), fill `sender.json` (see `examples/`), then run
`scripts/merge_letters.py ranked.csv sender.json --top 50`. It writes `letters.html` (one letter a page, print to PDF), `followups.html` (dated eight days later) and `mailing_list.csv` (with reply and stop columns). Names in `do_not_mail` are skipped.

### Step 6: read every letter before it is mailed
Check the owner name, the address and that the reason is true for that building today. Remove anyone who has asked not to be contacted.

### Step 7: follow up once, then stop
Day 8: the three-sentence note. After that, stop, or the moment anyone asks you to. Log replies in `mailing_list.csv`.

Use `templates/letter.md` for a single hand-written letter.
