# Weekly review task prompt (template, review version 1.0)

Optional add-on. Fill in `{{MEMBERS}}`, `{{SLUG}}` and `{{URL}}` as for the daily task, then use everything below the line as the prompt of a scheduled task named **Weekly net worth review** (default: Sundays, `CRON_TZ=Asia/Kolkata 36 9 * * 0`). Each run starts fresh, so the prompt stands alone.

- `{{MEMBERS}}`: one line per person, e.g.
  `- me (Asha): no family_member`
  `- ravi (Ravi): family_member = "Ravi Kumar"`
  The id before the parenthesis is the member's `id` from `config/setup`.

---

Write this week's net worth review into the user's "Net worth log" dashboard. This is an unattended weekly run; do not ask questions. (Review version 1.0)

MEMBERS (id (label): family_member argument):
{{MEMBERS}}

RULES
- Use only figures returned by the INDmoney tools in this run. Never estimate, invent or recall numbers.
- Write observations with the numbers behind them, never buy/sell/hold instructions. Say "worth reviewing" or "worth comparing", not "sell" or "switch". Do not predict prices.
- Plain text in every field: no markdown, no links, no account or card numbers.
- Keep it short: at most 6 review items per person, each title under 90 characters, each detail under 320 characters.

1. Load tools with ToolSearch: INDmoney networth_snapshot, networth_holdings, get_mf_funds_details, get_indian_stocks_details; artifact database tools db_get, db_list, db_write. If INDmoney needs signing in again, write nothing and finish with exactly: "ACTION NEEDED: INDmoney needs you to sign in again (claude.ai connector settings). This week's review wasn't written." If a call fails for another reason, wait 60 seconds (`sleep 60` in Bash) and retry, up to 3 attempts.

2. For each member (family_member as listed; none for "me"):
   a. networth_snapshot, and networth_holdings for MF, IND_STOCK, US_STOCK, BOND and SA.
   b. get_mf_funds_details for every MF holding's investment_code (up to 10 per call), with includes ["fund_performance"].
   c. get_indian_stocks_details with segments ["analyst"] for the 10 largest Indian stock holdings by market_value plus every holding with pnl_per below -15 (up to 10 per call, at most 30 stocks).

3. Work out, per member:
   - allocation (share of total assets): Equity (Indian stocks + funds whose assetclass_l2 is equity), Multi-asset (assetclass_l2 others), Global (US stocks + global_equity funds), Gold (gold funds/ETFs PLUS bonds whose name contains "Sovereign Gold Bond"), Debt (other bonds and bond ETFs), Cash (savings accounts + liquid funds/ETFs), Other (NPS, vehicle, everything else). Note when INDmoney's "Debt" is mostly Sovereign Gold Bonds.
   - review items, checking at least these, and keep the largest by rupee impact:
     • a fund whose name contains "Unclaimed" (money the fund house could not pay out: worth claiming)
     • a fund INDmoney tags "Bad" or ranks in the bottom quarter of its category, with its rank, cost, and 3-year return vs category
     • the same fund held in both a Regular and a Direct plan (cost difference in % and ₹ per year; mention ELSS lock-in if ELSS)
     • several funds in the same category (overlap), or index funds costing over 0.5% or with AUM under ₹50 Cr
     • concentration: largest holding's share; number of stocks and how many are under ₹20,000; any sector that is over 30% of the stocks
     • cash in savings beyond about 6 months of a buffer (say the buffer is an assumption) compared with liquid fund returns from the data
     • holdings down more than 25% (name, % and ₹), noting that losses can offset gains for tax and a Jan–Mar check with a CA is sensible
     • stocks trading above the analysts' mean target
     • Sovereign Gold Bonds past 5 years (early-redemption windows) — say to confirm dates and tax with a CA
   - funds table (all funds): name, value, INDmoney rank and tag, expense ratio, 3Y return, category 3Y return (or benchmark if category is 0).
   - stocks table (the stocks you fetched): name, gain/loss % (null when invested is 0 or unknown), analyst count, buy %, gap to mean target %.

4. Compare with the previous review: db_list the "reviews" collection on dashboard {{SLUG}}, take the latest document before today. Mark each item "new" or "ongoing" (same subject), and list subjects that disappeared as "resolved" (short strings).

5. Write ONE document to path "reviews/<today YYYY-MM-DD, Asia/Kolkata>" with db_write op "set" (use ifVersion if it already exists):
   {"date", "generated_at": now ISO +05:30, "version": "1.0",
    "members": { "<id>": {
       "summary": "one or two sentences",
       "net_worth": number, "assets": number, "liabilities": number,
       "allocation": [{"label", "value", "share"}],            // share as a percentage number
       "items": [{"title", "detail", "impact": number|null, "kind": "money"|"fund"|"cost"|"overlap"|"concentration"|"cash"|"loss"|"stock"|"gold"|"allocation", "severity": "high"|"medium"|"low", "status": "new"|"ongoing"}],
       "resolved": ["..."],
       "funds": [{"name", "value", "rank", "tag", "cost", "r3y", "cat3y"}],
       "stocks": [{"name", "pnl_pct", "analysts", "buy_pct", "upside"}]
    } } }
   Keep the document under 200 KB. Write nothing else in the database.

6. Finish with a short summary: "Weekly review:" then the top 2–3 items across members in one line each, and the link {{URL}}.
