# INDmoney Net Worth Log: a Claude skill

**Free · unofficial · read-only · not financial advice**

INDmoney shows your net worth as it is *right now*, but it keeps no day-by-day history. This Claude skill builds that history for you. Every morning it takes one snapshot from your INDmoney account, for you and for any family members who share their portfolio with you, and saves it to a private dashboard in your own Claude account.

Install and update guide: [nagarajanseshadri.com/networth-log](https://nagarajanseshadri.com/networth-log/)

## What you get

- **A private dashboard** with Family and per-person tabs, net worth on the latest day, change since the previous day and since the first log, assets and liabilities.
- **A trend chart** of net worth over the days, with a tooltip for any day, a switch to show assets **before liabilities**, and a **date range**: 3 months to 5 years, or custom dates.
- **What moved**: which part of your net worth (mutual funds, bonds, Indian stocks, US stocks, NPS, savings, vehicle, other, loans, card dues) changed the most.
- **Loans and credit cards**, one by one, with what's owed and the change since the previous day.
- **Bank accounts**: each savings account's balance and change, so you can see which one moved.
- **A day-by-day ledger** of values as INDmoney reported them each morning, with **+** to expand "Other assets" and ⓘ notes on the columns.
- **Weekly review (optional)**: every Sunday, a short review of your real allocation (gold bonds counted as gold), funds INDmoney ranks low, costs, overlaps, idle cash and big losses, each with the numbers behind it. Observations, not advice.
- **Where the change came from**: any change in net worth split into market gains and money saved from income (added to investments, bank balances, loans paid down).
- **Credit score badge (optional)**: tell Claude your CIBIL, Experian or CRIF score (or attach a screenshot) and it shows at the top with the change since last time.
- **Insurance from email (optional)**: Claude finds your policies in Gmail (read only) and in policy documents you attach, you confirm the list, and the weekly review watches for renewals, payouts and lapses. Only the last 4 digits of policy numbers are kept. Switch the headline between net worth with and without policy values.
- **SIPs and brokers**: every active SIP with the monthly total, and which broker holds your stocks, refreshed by the weekly review.
- **Missed-day warnings**: the status line turns red if a morning wasn't logged, for example because your INDmoney sign-in expired.
- **A daily scheduled task** that runs in the cloud at 8:40 am IST, so your computer and phone can be off. Its summary flags big bank-balance moves and any credit card dues.
- **Updates that come to you**: the dashboard updates itself; rare task changes take one click and one paste.

Why 8:40 am? It's before the 9:00 pre-open, so each entry is a clean end-of-day picture: Indian stocks at the previous close, mutual fund NAVs from the previous evening, and US stocks after their overnight close. Each entry describes the **previous trading day**.

## What you need

- A Claude account with **Skills** and **code execution** turned on
- The **official INDmoney connector** for Claude: `https://mcp.indmoney.com/mcp` (setup guide: [indmoney.com/mcp](https://www.indmoney.com/mcp))
- Claude features that let a dashboard keep its own data, and **scheduled tasks**. Availability can depend on your plan. If scheduled tasks aren't available, the skill still builds the dashboard and logs today, and tells you the daily run can't be scheduled.

## Install

1. Download `indmoney-networth-log.zip` from the [latest release](../../releases/latest) (or from [nagarajanseshadri.com/networth-log](https://nagarajanseshadri.com/networth-log/)).
2. Add it to Claude. In the Claude app: **Plugins → Add → Upload plugin**. On the web: **Customize → Skills**, click **+**, then **Create skill → Upload a skill**. Choose the zip.
3. Connect INDmoney: **Settings → Connectors → Add custom connector**, paste `https://mcp.indmoney.com/mcp`, and sign in on INDmoney's own page.
4. In a new chat, say: **"Set up my INDmoney net worth log."**

Claude will ask which family members to include, publish your private dashboard, log today, and schedule the morning run.

To try it before committing to a daily run, say: *"Set up my INDmoney net worth log. This is a test: schedule the run once, 10 minutes from now, instead of daily."*

## Updating

**Installed before 1.3 (for example, from the first release)?** Do one last manual update:

1. Download the new `indmoney-networth-log.zip` from the [latest release](../../releases/latest).
2. Add it to Claude the same way as above. It replaces the old copy.
3. In a new chat, say: **"Update my INDmoney net worth log."** Claude updates your dashboard and morning task in place. Your logged history is kept and nothing is duplicated.

**From 1.3 on, updates come to you:**

- **Most updates need nothing.** Your dashboard loads its code from this project's published package (`indmoney-networth-log@1` on npm, via jsDelivr), so improvements appear the next time you open it.
- **Rarely, the morning task needs a change.** Your dashboard then shows a yellow **ONE STEP** banner with a **Copy update message** button. Click it, open a new chat in Claude, paste and press Enter.
- Prefer a dashboard that never changes on its own? Say *"Switch my net worth log dashboard to a fixed copy."*

## What's new

- **1.18.0**: Cleaner layout (Overview and More tabs; one "What changed" section) and a Holdings table for INDmoney users with each holding's value, gain and day change (task 1.9.0).
- **1.17.2**: Paisa Pulse Holdings: Change is against the last trading day's close.
- **1.17.1**: Paisa Pulse Holdings: closed groups, pages of 10/20/50, View all.
- **1.17.0**: Colour themes (Paisa green, Ocean, Sunset, Classic yellow) and more colourful tables; pick in the footer or ask Claude to save a default.
- **1.16.3**: Paisa Pulse Holdings table: group by type or by demat account, search, sort and filter.
- **1.16.2**: New colours: deep green in light mode, near-black and mint in dark mode.
- **1.16.1**: Paisa Pulse dashboards show every holding at that morning's price; nothing changes for INDmoney users.
- **1.16.0**: the dashboard also serves Paisa Pulse (CAS holdings at public prices); nothing changes for INDmoney users.
- **1.15.2**: morning summary uses crores for ₹1 Cr and above.
- **1.15.1**: housekeeping only (the author's own dashboard keeps its stats marker in task updates).
- **1.15.0**: P2P lending from a Rang De statement (CSV): counted in net worth, with a P2P lending table (money in and out, value, XIRR), loans that stopped repaying, and a monthly refresh reminder. Optional task 1.8.0 and review 1.5 for those who import one.
- **1.14.2**: Send feedback link in the dashboard footer, to the guide page's feedback form.
- **1.14.1**: real estate added in INDmoney is counted in net worth but never shown as a market gain; "Without real estate" figure, home equity under Loans, and real estate as its own line in the weekly review (1.4).
- **1.14.0**: a **Coming up** section with everything due in the next 35 days: loan EMIs, mandates, UPI AutoPay and subscriptions (from your bank and service emails, or from you), plus SIPs and insurance premiums; EMIs due within 3 days show under Needs attention. Weekly review 1.3 keeps them current. In the last week of each month, the dashboard and the morning summary (task 1.7.0) show next month's estimate by account.
- **1.13.1**: a one-time dashboard banner with the two steps to add your CAMS statement (and a note that the monthly NSDL / CDSL CAS email won't work); sold funds stored as one combined entry.
- **1.13.0**: mutual fund XIRR since your first investment, from your CAMS / KFintech statement (imported once in Claude); the morning task (1.6.0) saves each fund's units and value so it stays current, and its check-in sends only the version.
- **1.12.0**: adjusted figures for two known INDmoney problems: a joint loan listed for two family members is counted once in the family total, and an overnight price jump with nothing bought or sold (a pricing error) keeps the previous day's value. Each adjustment is explained on the dashboard, and your log keeps INDmoney's original numbers. New **Returns** section with return and XIRR by investment type (XIRR after 90 days). The morning summary (task 1.5.0) does the same; one-step task update for existing users.
- **1.11.0**: the morning check-in sends a random install code (task 1.4.0), so distinct users can be counted; one-step task update for existing users.
- **1.10.0**: a compact, one-page layout with folding sections; gains and losses show market changes only.
- **1.9.0**: a "Needs attention" box at the top, your top 3 gains and losses, and 1-day to 1-month ranges (1 day by default).
- **1.8.0**: see where each change came from (markets vs money you saved), and a credit score badge with the change since last time.
- **1.7.0**: insurance from email: your policies, renewals, payouts and lapses, found in Gmail and confirmed by you.
- **1.6.0**: your SIPs (with the monthly total) and where your stocks are held, by broker, added to the weekly review and shown in the dashboard.
- **1.5.1**: a "New: weekly review" banner at the top of the dashboard, and setup runs your first review straight away.
- **1.5.0**: optional weekly review every Sunday, shown in the dashboard. Already on 1.3+? Your dashboard shows a "Copy setup message" card: paste it into Claude to turn it on.
- **1.4.0**: pick the date range for the chart and table: 3 months (default), 6 months, 1, 2, 3 or 5 years, or custom dates. Arrives automatically on 1.3+ dashboards.
- **1.3.0**: the dashboard updates itself; the morning task saves everything INDmoney reports, so new features can use days already logged; rare task changes take one click and one paste; anonymous daily usage count.
- **1.2.0**: loans and credit cards listed one by one; net worth with or without liabilities; bank-by-bank balances; **+** and ⓘ details in the table; big-move and card-due notes in the morning summary; update mode.
- **1.0.0**: first release.

## Privacy

- Everything is created **in your own Claude account**, under **your own INDmoney sign-in**. Your figures are never sent anywhere else.
- The INDmoney connector is **read-only**: no trades, no transfers, no changes to your account.
- The dashboard is **private to you** by default. Only you, the owner, can write to it, and the page itself never writes.
- **Anonymous usage count:** each morning your task reads one small public file on nagarajanseshadri.com and sends only its version number. No install code, no names, emails, figures or IP addresses are kept. (Tasks 1.4.0–1.5.0 also sent a random install code; from task 1.6.0 it is no longer sent.)
- **The dashboard runs this project's code**, loaded from the published npm package. Dashboard pages in Claude can't send data to other websites.

## Things to know

- **Missed days can't be filled in later.** INDmoney has no history, so if a morning's run fails (most often because the INDmoney sign-in expired), that day is lost. The run's summary starts with **ACTION NEEDED** when that happens. To hear about it the same day, turn on notifications for the task in its scheduled-task settings.
- **The trend line starts on day two.**
- **Changing it later**: ask Claude to add or remove a family member, or change the time. Removing someone keeps their past rows.

## What's in this repo

```
skills/indmoney-networth-log/
├── SKILL.md                         # instructions Claude follows to set up or update everything
├── assets/shell.html                # the page each dashboard is published as (loads the package)
├── assets/dashboard.html            # dashboard source
├── assets/standalone.html           # self-contained build, for a fixed copy
└── references/daily-task-prompt.md  # template for the daily scheduled task
dashboard-package/                   # npm package every dashboard loads (dist/dashboard.js)
build.py                             # builds dashboard-package and the shell from the source
.claude-plugin/                      # plugin + marketplace files for Claude Code
```

**Releasing:** run `python3 build.py`, bump `dashboard-package/package.json`, `npm publish` from `dashboard-package/` (it then waits for jsDelivr and refreshes its cache by itself, so dashboards pick up the new version within minutes; if it says to, run the `curl` line it prints), and attach the new skill zip to a GitHub release. When the task prompt changes, also bump `TASK_VERSION` in `assets/dashboard.html` and the version in `daily-task-prompt.md`.

## Related skills

- **Paisa Pulse**: the same daily net worth log without INDmoney. Holdings come from the monthly NSDL/CDSL CAS statement and are valued each morning at public NSE/BSE closing prices and AMFI NAVs, on the same dashboard.
- **Paisa Trail**: where your money goes, from your bank statements.

## Disclaimer

This is an independent, unofficial project. It is not affiliated with, endorsed by, or supported by INDmoney or Anthropic. It is a tracking tool, not financial advice. Figures are shown as INDmoney reports them and may differ from your statements.

## Author

**Nagarajan Seshadri**, an ecommerce technology consultant in Chennai
[nagarajanseshadri.com](https://nagarajanseshadri.com) · [LinkedIn](https://www.linkedin.com/in/nagarajanseshadri/)

Issues and suggestions are welcome. Open an issue in this repo.

## License

[MIT](LICENSE)
