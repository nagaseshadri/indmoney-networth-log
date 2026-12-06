#!/usr/bin/env python3
"""Rang De (P2P lending) account statement CSV -> p2p/<member> document for the net worth log.

Usage:  python3 rangde_import.py <statement.csv> --member me [--out p2p.json]

Reads the "Account Statement" CSV that Rang De lets you download (summary lines, then
Date, Transaction Type, Credit, Debit, Balance). Use the full period from your first
investment to today, so every loan and every rupee in and out is included.

Only totals and dates are kept. Borrower names are read to group repayments by loan and
then dropped: they never appear in the output.

Value counted in net worth = principal still lent out (invested - principal repaid)
                             + money sitting in the Rang De wallet.
Return (XIRR) uses only money between your bank and Rang De: money added (investments and
compliance fees) is money in, auto-withdrawals to your bank are money out, and the value
above closes the flows on the statement's last date.
"""
import argparse, csv, json, re, sys, datetime as dt
from collections import defaultdict

DATE = re.compile(r"^\d\d \w{3} \d{4}$")


def day(s):
    return dt.datetime.strptime(s.strip(), "%d %b %Y").date()


def xirr(flows):
    """flows: [(date, amount)], money in negative. Bisection on NPV; None if no sign change."""
    if not flows or not any(a < 0 for _, a in flows) or not any(a > 0 for _, a in flows):
        return None
    t0 = min(d for d, _ in flows)
    npv = lambda r: sum(a / (1 + r) ** ((d - t0).days / 365.0) for d, a in flows)
    lo, hi = -0.99, 10.0
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(300):
        m = (lo + hi) / 2
        if npv(lo) * npv(m) <= 0:
            hi = m
        else:
            lo = m
    return round((lo + hi) / 2, 4)


def parse(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    summary = {}
    for r in rows:
        if len(r) >= 2 and r[0].strip().endswith(":"):
            m = re.search(r"-?\d[\d.]*", r[1].replace(",", ""))
            if m:
                summary[r[0].strip().rstrip(":")] = float(m.group(0))
    tx = []
    for r in rows:
        if len(r) >= 5 and DATE.match(r[0].strip()):
            try:
                tx.append((day(r[0]), " ".join(r[1].split()), float(r[2] or 0), float(r[3] or 0), float(r[4] or 0)))
            except ValueError:
                pass
    if not tx:
        sys.exit("No transactions found. Is this the Rang De account statement CSV?")
    return summary, tx


def build(path, member):
    summary, tx = parse(path)
    invested, principal, interest = defaultdict(float), defaultdict(float), defaultdict(float)
    last_paid, first_out = {}, {}
    flows = defaultdict(float)          # external cash: bank <-> Rang De, netted by day
    added = withdrawn = fees = 0.0
    unknown = set()
    series, net_in = [], 0.0
    out_total = 0.0
    for i, (d, t, cr, db, bal) in enumerate(tx):
        low = t.lower()
        if low.startswith("money added") or (low.startswith("compliance fee") and cr > 0):
            flows[d] -= cr; added += cr; net_in += cr
        elif low.startswith("autowithdrawal") or low.startswith("withdraw"):
            flows[d] += db; withdrawn += db; net_in -= db
        elif low.startswith("compliance fee"):
            fees += db
        elif low.startswith("money invested"):
            loan = re.sub(r"^.*? in ", "", t, count=1).strip().lower()
            invested[loan] += db; first_out.setdefault(loan, d); out_total += db
        elif low.startswith("repayment principal"):
            loan = t.split(" from ", 1)[-1].strip().lower()
            principal[loan] += cr; last_paid[loan] = d; out_total -= cr
        elif low.startswith("repayment interest"):
            loan = t.split(" from ", 1)[-1].strip().lower()
            interest[loan] += cr; last_paid[loan] = d
        else:
            unknown.add(re.sub(r" (in|from) .*$", "", t))
        # value at the end of each day: principal lent out + wallet balance
        if i == len(tx) - 1 or tx[i + 1][0] != d:
            v = round(max(0.0, out_total) + bal, 2)
            if not series or series[-1][1] != v or series[-1][2] != round(net_in, 2):
                series.append([d.isoformat(), v, round(net_in, 2)])
    asof = tx[-1][0]
    wallet = round(tx[-1][4], 2)
    outstanding = {k: invested[k] - principal[k] for k in invested}
    lent_out = round(sum(max(0.0, v) for v in outstanding.values()), 2)
    value = round(lent_out + wallet, 2)
    fl = sorted((d, a) for d, a in flows.items() if abs(a) >= 0.01)
    x = xirr(fl + [(asof, value)])

    running = [k for k, v in outstanding.items() if v >= 1]
    closed = [k for k, v in outstanding.items() if v < 1]
    # loans to check: paid before but nothing for 40+ days (late), or nothing yet 40+ days after lending
    late, none_yet = [], defaultdict(lambda: {"count": 0, "outstanding": 0.0})
    for k in running:
        gap = (asof - (last_paid.get(k) or first_out[k])).days
        if gap <= 40:
            continue
        if k in last_paid:
            late.append({"kind": "late", "since": first_out[k].isoformat(), "last_paid": last_paid[k].isoformat(),
                         "days": gap, "outstanding": round(outstanding[k], 2)})
        else:
            g = none_yet[first_out[k].isoformat()]
            g["count"] += 1; g["outstanding"] += outstanding[k]
    watch = sorted(late, key=lambda w: -w["days"]) + [
        {"kind": "none_yet", "since": s, "count": g["count"], "outstanding": round(g["outstanding"], 2),
         "days": (asof - dt.date.fromisoformat(s)).days}
        for s, g in sorted(none_yet.items())]

    warnings = []
    for key, mine in (("Total Invested Amount", sum(invested.values())), ("Total Principal Received", sum(principal.values())),
                      ("Total Interest Received", sum(interest.values())), ("Total Compliance Fee", fees)):
        if key in summary and abs(summary[key] - mine) > 1:
            warnings.append(f"{key}: statement says {summary[key]:,.2f}, transactions add up to {mine:,.2f}")
    if unknown:
        warnings.append("Transaction types not recognised (left out): " + ", ".join(sorted(unknown))[:300])
    if wallet < -1:
        warnings.append("Wallet balance is negative on the last line")

    return {
        "member": member, "platform": "Rang De", "kind": "p2p", "version": "1.0",
        "imported": dt.date.today().isoformat(),
        "statement": {"from": tx[0][0].isoformat(), "to": asof.isoformat()},
        "value": value, "lent_out": lent_out, "wallet": wallet,
        "put_in": round(added, 2), "withdrawn": round(withdrawn, 2),
        "invested": round(sum(invested.values()), 2), "principal_back": round(sum(principal.values()), 2),
        "interest": round(sum(interest.values()), 2), "fees": round(fees, 2),
        "loans": {"count": len(invested), "running": len(running), "repaid": len(closed)},
        "xirr": x,
        "flows": [[d.isoformat(), round(a, 2)] for d, a in fl],
        "series": series,
        "watch": watch,
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--member", default="me")
    ap.add_argument("--out")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9-]{1,40}", a.member):
        sys.exit("--member must be the member id used in the log (e.g. me)")
    doc = build(a.csv, a.member)
    s = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if a.out:
        open(a.out, "w").write(s)
    else:
        print(s)
    L = lambda v: f"₹{v:,.0f}"
    print(f"\nRang De as of {doc['statement']['to']}: value {L(doc['value'])} (lent out {L(doc['lent_out'])} + wallet {L(doc['wallet'])})", file=sys.stderr)
    print(f"Put in {L(doc['put_in'])}, withdrawn {L(doc['withdrawn'])}, interest {L(doc['interest'])}, fees {L(doc['fees'])}", file=sys.stderr)
    print(f"Loans {doc['loans']['count']} ({doc['loans']['running']} running, {doc['loans']['repaid']} repaid); XIRR "
          + ("—" if doc['xirr'] is None else f"{doc['xirr']*100:.1f}%"), file=sys.stderr)
    for w in doc["watch"]:
        if w["kind"] == "late":
            print(f"  late: lent {w['since']}, last paid {w['last_paid']} ({w['days']} days), {L(w['outstanding'])} owed", file=sys.stderr)
        else:
            print(f"  no repayment yet: {w['count']} loan(s) from {w['since']} ({w['days']} days), {L(w['outstanding'])}", file=sys.stderr)
    for w in doc["warnings"]:
        print("  warning: " + w, file=sys.stderr)
    print(f"Document size: {len(s.encode())/1024:.1f} KB", file=sys.stderr)


if __name__ == "__main__":
    main()
