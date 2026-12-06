# P2P lending from a Rang De statement (p2p version 1.0)

INDmoney doesn't see peer-to-peer lending, so the net worth log adds it from the platform's own statement. Rang De is supported today; the document shape is platform-neutral, so other platforms can follow.

## What the user provides

The Rang De **account statement CSV**, for the full period from their first investment to today. In the Rang De app or website: account statement, pick the full date range, download as CSV. Attach it in chat. Nothing is needed from Gmail, and there is no password.

How often: once to start, then about **once a month**. Between imports the dashboard carries the last value forward; the weekly review reminds them when the statement is over 30 days old, and the dashboard says so after 35 days.

## Import

1. Save the attachment to its own empty folder and run:
   `python3 -I scripts/rangde_import.py <statement.csv> --member <member id> --out p2p.json`
   (`me` for the user; a family member's id from `config/setup.members`). The script prints a summary on stderr.
2. Show the user, in a few lines: value counted in net worth (still lent out + wallet), put in, withdrawn to the bank, interest received, fees, loans running / repaid, XIRR, and the loans to check (late ones, and groups with no repayment yet). Explain once why early XIRR is low: the compliance fee is paid when lending, interest arrives over the loan's life.
3. Show any `warnings` (statement totals that don't match the transactions, unknown transaction types). If the statement doesn't start at the first investment (the first line isn't money being added), say the XIRR and history will be incomplete and ask for the full-period statement.
4. After the user confirms, save with db_write `set` to `p2p/<member id>` (read it first and pass `ifVersion` if it exists). Keep the script's JSON exactly. Then merge `"p2p": "1.0"` into `config/setup`.
5. Delete the CSV and p2p.json from the workspace.

## Rules

- Never store, repeat in the summary or save borrower names, Rang De account or user IDs, or bank details. The script reads names only to group repayments by loan and drops them.
- Never estimate a value: the dashboard uses only the imported figures.
- Don't call a loan defaulted. "No repayment for N days" is what the statement shows; some loans repay in one lump sum at the end, and the platform's app shows each loan's schedule.
- Observations only, never lending or withdrawal advice.

## How the dashboard uses it

- Each logged day gets `p2p` (value from the statement's day-end series on or before that date) and `p2p_i` (money put in less money withdrawn). Both are added to assets, net worth and invested. INDmoney's logged figures are never changed in the database.
- The change in `p2p - p2p_i` shows as "P2P lending: interest less fees" in What moved.
- A **P2P lending** table in Returns: platform, since, put in, taken out, value and XIRR since the first investment, with the loans to check and a reminder when the statement is over 35 days old.
- The morning summary (task 1.8.0+) adds one line with the P2P value and statement date; the weekly review (1.5+) adds items for late loans and an old statement, and a "P2P lending" allocation line.

## Document schema (`p2p/<member id>`)

```
{"member", "platform": "Rang De", "kind": "p2p", "version": "1.0", "imported": "YYYY-MM-DD",
 "statement": {"from", "to"},
 "value", "lent_out", "wallet", "put_in", "withdrawn", "invested", "principal_back", "interest", "fees",
 "loans": {"count", "running", "repaid"}, "xirr": number|null,
 "flows": [["YYYY-MM-DD", amount]],          // bank <-> platform, netted by day, money in negative
 "series": [["YYYY-MM-DD", value, net_in]],  // day-end values, on days that changed
 "watch": [{"kind": "late", "since", "last_paid", "days", "outstanding"} |
           {"kind": "none_yet", "since", "count", "outstanding", "days"}],
 "warnings": [string]}
```
