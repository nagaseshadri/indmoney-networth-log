## INDmoney Net Worth Log v1.13.0

**Mutual fund XIRR since your first investment.** INDmoney shows what your funds are worth today, not how they grew since you started. Add your mutual fund statement (CAS) once and the Returns section gets a **Mutual funds** table:

- for each fund: when you started, what you put in, what you took out, its value now and its **XIRR** (yearly return that counts every SIP, top-up and withdrawal fairly)
- funds you've already sold, in one row
- a total for all your funds, where a switch from one fund to another counts as neither money in nor out

**Adding the statement.** In Claude, say "Please add my mutual fund statement (CAS) to my INDmoney net worth log" (the dashboard has a button that copies this). Claude finds the CAMS / KFintech statement in Gmail if you allow it, uses one you attach, or walks you through requesting one (choose a new password just for it). It asks for that password once, uses it to open the file and doesn't save it. Folio numbers, PAN and contact details are never kept.

**Stays current on its own.** The morning task (1.6.0) now also saves each fund's units and value, so the table updates every morning without a new statement. Your dashboard shows a **Copy update message** button for this one-step task update.

**Updates reach every dashboard straight away.** From this version the dashboard checks for a newer release each time it opens and, if there is one, loads it, so nobody stays on yesterday's copy after a release (including inside the Claude app's side pane).

**Smoother task update.** The morning task's daily check-in now sends only its version number. The random install code from task 1.4.0 is no longer sent, so the one-step task update applies cleanly.

Guide: https://nagarajanseshadri.com/networth-log/
