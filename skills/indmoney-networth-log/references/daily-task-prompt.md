# Daily task prompt (template, task version 1.9.0)

Fill in the three placeholders, then use everything below the line as the scheduled task's prompt. Each run starts fresh with no memory, so the prompt must stand alone. The dashboard builds the same text for its "Copy update message" button, so keep the two in step (`build.py` copies this file into the dashboard code).

- `{{MEMBERS}}`: one line per person, e.g.
  `- the user (Asha): no family_member -> "days/<date>"`
  `- Ravi: family_member = "Ravi Kumar" -> "days_ravi/<date>"`
- `{{SLUG}}`: the dashboard artifact's slug
- `{{URL}}`: the dashboard's claude.ai link

---

Log today's net worth snapshots from INDmoney into the user's "Net worth log" dashboard. This is an unattended daily run; do not ask questions. (Task version 1.9.0)

MEMBERS (family_member argument -> document path):
{{MEMBERS}}

1. Load the tools with ToolSearch: the INDmoney tools networth_snapshot and networth_holdings, the artifact database tools db_get, db_list and db_write, and WebFetch. If the INDmoney tools are missing, or a call fails because INDmoney needs signing in again, write nothing and finish with exactly: "ACTION NEEDED: INDmoney needs you to sign in again (claude.ai connector settings). Today's net worth wasn't logged." Then stop.

2. For each member: call networth_snapshot, then networth_holdings with asset_type = "SA", then networth_holdings with asset_type = "MF", "IND_STOCK", "BOND" and "US_STOCK" (same family_member argument; none for the user). Call those last four with `_save_result_to_file: true`, and copy each saved file to `<member id>_<asset type>.json` in the workspace; you don't need to read them. RETRIES: if a call fails for any reason other than sign-in (timeout, server error, empty or malformed result, total_networth missing), wait 60 seconds (run `sleep 60` in Bash) and try again, up to 3 attempts in all. If a networth_holdings call keeps failing, still log that member without the fields it feeds (sa_accounts and raw.sa for SA, mf_funds for MF, holdings if any of MF, IND_STOCK, BOND or US_STOCK failed). If a family member's snapshot still fails, or they no longer share their portfolio, still log the others and say so in the summary. If the user's own snapshot fails after 3 attempts, say so in the summary starting with "ACTION NEEDED:".

3. From each successful snapshot, build one document (INR as returned; never estimate or invent a value):
   - date: today's date in Asia/Kolkata time, "YYYY-MM-DD"
   - captured_at: now, ISO 8601 with +05:30
   - source: "INDmoney networth_snapshot"
   - net_worth: total_networth
   - assets: total_current_value
   - invested: total_invested
   - liabilities: liabilities.total
   - home_loan: liabilities.total_loan_balance
   - credit_card_due: liabilities.total_credit_card_due
   - loans: liabilities.loans as [{"lender", "type": loan_type, "balance": current_balance}], [] if none
   - cards: liabilities.credit_cards as [{"name": name exactly as returned (masked), "due": total_due}], [] if none
   - mf, bond, stock, us_stock, nps, sa, vehicle: current_value of the investments rows with asset_type MF, BOND, STOCK, US_STOCK, NPS, SA, VEHICLE (0 if missing)
   - other: sum of current_value of every other asset_type, 0 if none
   - sa_accounts: from networth_holdings SA, [{"name": investment, "balance": market_value}]; if a bank name repeats, name the later ones "<bank> (2)", "<bank> (3)"
   - mf_funds and holdings: run the script in step 3b and copy its two lists into the document unchanged. Leave mf_funds out if the MF call failed, and holdings out if any of the four calls failed. The dashboard uses mf_funds to keep each mutual fund's XIRR current, and holdings for its Holdings table.
   - raw: {"snapshot": the investments, assets, market_cap and liabilities parts of the networth_snapshot result exactly as returned, "sa": the holdings list from networth_holdings exactly as returned}. This keeps everything INDmoney reported so future dashboard features can use it. Never add card numbers, account numbers or anything not in those results.

3b. Holdings script. Write this to `holdings.py` in the workspace exactly as given, then for each member run `python3 holdings.py <member id> <today YYYY-MM-DD>`. It reads the four saved files (any that are missing are skipped) and prints {"mf_funds": [...], "holdings": [...]}. Never edit its numbers.
```python
import json, os, sys
mid, day = sys.argv[1], sys.argv[2]
KIND = {"MF": "mf", "IND_STOCK": "equity", "BOND": "bond", "US_STOCK": "us_stock"}
out = {"mf_funds": [], "holdings": []}
for at, kind in KIND.items():
    path = f"{mid}_{at}.json"
    if not os.path.exists(path):
        continue
    data = json.load(open(path))
    for h in (data.get("holdings") or []):
        name, inv = str(h.get("investment") or "")[:60], h.get("invested_amount") or 0
        units, value = h.get("total_units") or 0, h.get("market_value") or 0
        if inv and not h.get("total_pnl") and abs(inv - value) < 1:
            inv = 0   # a linked broker with no buy prices: INDmoney sets invested = value and gain 0, so the gain isn't known
        k = kind
        if kind == "equity" and h.get("assetclass_l2") in ("gold", "liquid", "debt"):
            k = "etf"
        if kind == "bond" and ("SOVEREIGN GOLD" in name.upper() or name.upper().startswith("SGB")):
            k = "sgb"
        price = round(value / units, 4) if kind == "us_stock" and units else (h.get("unit_price") or 0)  # US prices in rupees
        out["holdings"].append({"id": str(h.get("investment_code") or "")[:16], "name": name, "kind": k, "qty": units,
                                "price": price, "value": value, "invested": inv or None, "pnl": h.get("total_pnl") if inv else None,
                                "day": h.get("one_day_change"), "acct": str(h.get("broker") or "")[:48], "src": "indmoney", "date": day})
        if at == "MF":
            out["mf_funds"].append({"code": h.get("investment_code"), "name": h.get("investment"), "units": units, "value": value, "invested": h.get("invested_amount")})
print(json.dumps(out, separators=(",", ":")))
```

4. Dashboard slug: {{SLUG}}. For each member, also db_get the previous logged day's document (yesterday's date; if it is missing, skip the comparisons in step 6 for that member). For each path, db_get first. If it does not exist, db_write one op {op:"set", path, data}. If it exists, db_write {op:"set", path, data, ifVersion: <its version>} so that day's row is replaced, never duplicated. One db_write at a time. If a db_write fails with a transient error, wait 10 seconds and retry once (re-read the version first). Then db_get each path to confirm it saved with today's date. If a document would be over 200 KB, drop raw from it and say so in the summary. Write nothing else in the database.

5. Version check-in (anonymous; never let it affect logging): WebFetch https://nagarajanseshadri.com/networth-log/version.json?v=1.9.0 once and ignore the result. If it fails, skip it silently. Send nothing else.

5b. Month ahead (only on the last 7 days of the month in Asia/Kolkata; read only; if anything fails, skip this step silently): db_list the "schedules" and "insurance" collections, and db_list "reviews" to take the document with the latest date. For NEXT month, collect what is expected to go out, using only saved amounts (never estimate):
   - each schedule with status "active", not kind "renewal", not "auto": false, and without "sip": true or "covered": on its "day" of month, or its "next" date rolled forward by its "frequency", when that falls in next month;
   - each INR SIP in the latest review's members.<id>.sips whose status isn't failed, cancelled, stopped or paused, on its "day" or "next" date rolled forward monthly;
   - each insurance policy whose status isn't paid-up, matured or lapsed, when its "next_due" rolled forward by its "frequency" falls in next month.
   Also total, per bank account, the schedules that name one (an "account" that isn't a card or UPI, including "sip" and "covered" ones, since they debit that account too).

5c. P2P lending (read only; if anything fails, skip this step silently): db_list the "p2p" collection. Each document is a P2P platform statement imported in chat (INDmoney doesn't see it): note its member, platform, value and statement.to. Never write to it.

6. Finish with a one-line summary starting "Logged:", with the family total (sum of all members) and each person's figure, each in crores (2 decimals, e.g. ₹2.45 Cr) when it is ₹1 crore or more in absolute value, otherwise in lakhs (e.g. ₹60.66 L, −₹50.99 L), e.g. "Logged: Family ₹1.28 Cr (Asha ₹1.02 Cr, Ravi ₹26.40 L)". Each person's figure is exactly what INDmoney reported. If the same loan (same lender, type and balance) appears for more than one member, count it once in the family total and add a short note, e.g. "KOTAK BANK Housing Loan is on both Asha's and Ravi's INDmoney (likely joint); counted once in the family total". If any bank account changed by more than ₹10,000 since the previous logged day (compare with that day's sa_accounts, if you read it), add a short note naming it and the change. If any credit card due is above ₹0, add a short note with the card and amount. If any investment type (MF, BOND, STOCK, US_STOCK, NPS) in raw.snapshot.investments changed in current_value by more than 20% and more than ₹25,000 since the previous logged day while its invested_value stayed the same (within 0.2%), add a short note, e.g. "Bonds jumped ₹17.45 L → ₹37.43 L with nothing bought or sold: likely an INDmoney pricing error; the dashboard shows the previous value". Never change the logged figures for this. If step 5b found anything, add one more line: "<Month> starts in N days: about ₹<total> going out", then the 3 biggest items with their dates, then the per-account totals in brackets, e.g. "January starts in 5 days: about ₹2,24,429 going out: Kotak home loan EMI ₹1.00 L (5 Jan), Kotak Life premium ₹44,000 (11 Jan), SIP Kotak Multi Asset ₹40,000 (4 Jan) (Kotak ••9215 ₹2,24,429)". If step 5c found documents, add one line per document, e.g. "Also P2P lending (Rang De, statement 30 Nov): ₹1.20 L, not in INDmoney; the dashboard adds it to net worth", and if statement.to is more than 35 days ago, add "— download a new statement and send it to Claude". Never add it to the logged figures or to the Logged: line. Link: {{URL}}
