---
name: seller-radar
description: Rank apartment-building owners who may have a reason to sell, by joining a public-record signal file (overdue safety recertifications, code violations, tax delinquency) to a county parcel file and scoring six signals. Use when the user wants motivated-seller leads for 5 to 100 unit buildings in a county that publishes such records.
---

# Seller radar

Turns two public files into a ranked list of apartment owners. A high score means "several public records line up"; it never means the owner has said they want to sell. Never state otherwise.

## Inputs you need from the user
1. A **signal file**: one row per open item (a recertification, a code violation, a tax lien) with a parcel id, a due year and a status.
2. A **parcel file**: owner, mailing address, units, address, keyed by the same parcel id.
3. Optional: a **sales file** (parcel id, sale date, price) and an **owner portfolio file** (owner name to number of parcels owned in the county).
Help the user find them: search the county assessor / property appraiser open-data portal, the building or code department, and the tax collector. Link every source you use.

## Steps (run `scripts/seller_radar.py` with a config; see `examples/miami_config.json`)
### Step 1: load the signal records
Read every row and count them. Report the count.
### Step 2: keep only items still open
An item is open if its status is pending and nothing later was approved for the same building. Count the parcels with an open item.
### Step 3: join to the parcel file
Join on parcel id. Report how many matched and how many did not (and why: condos, split parcels).
### Step 4: drop public owners and keep the unit range
Remove governments, housing authorities, churches, schools and nonprofits with the `exclude_owner_regex`. Keep `units_min` to `units_max`. Report the count.
### Step 5: score six signals
Years overdue (4 points a year, cap 30), owner has to act (20), years since last priced sale (25 at 20+, 18 at 12-19, 10 at 7-11, 4 at 3-6, 15 if no sale on record), owner holds one or two parcels (10), mailing address out of state (10, or 3 in another city of the state), trust or estate in the name (5), and minus 20 if the owner bought in the last 3 years after the problem started. Edit the weights in the config and say so when you do.
### Step 6: sort
Highest score first, larger buildings first on ties.
### Step 7: write and check the list
Write `ranked.csv`. Then verify the top 10 by hand: check each item is still open with the city, and each owner against current title. Remove anything already resolved.

## Rules
- Public records only. No skip-tracing in this skill.
- Say the data can lag behind approvals. Say a score is a ranking of signals.
- Letters: use the `offer-letter` skill, one per building, never a template blast.

## Check
On the Miami data in `examples/` this reproduces the published list exactly: 383 buildings with identical scores.
