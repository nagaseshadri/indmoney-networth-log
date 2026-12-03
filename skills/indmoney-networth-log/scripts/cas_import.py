#!/usr/bin/env python3
"""Turn a CAMS / KFintech detailed CAS into the net worth log's mf_cas document.

Usage (in the chat session's workspace):
  pip install --break-system-packages -q casparser
  CAS_PASSWORD='<password the user typed>' python3 cas_import.py CAS.pdf \
      --holdings mf_holdings.json --member me --out mf_cas_me.json
  unset CAS_PASSWORD; rm CAS.pdf

  --holdings  the `holdings` list (or the whole result) of INDmoney networth_holdings
              asset_type "MF" for the same person, saved as JSON. Optional but strongly
              recommended: it links each fund to INDmoney and records today's units and
              value as the starting point for the dashboard's live XIRR.
  --parsed    use an already parsed casparser JSON instead of a PDF (testing).

Prints a plain summary for the user and writes the document. What is kept: fund names,
ISIN, AMFI code, plan, dated cash flows, units and values. What is never kept: folio
numbers, PAN, KYC status, investor name, email, mobile, address, nominees, advisor codes,
transaction descriptions. The PDF and password are not kept either.
"""
import argparse, datetime as dt, json, os, re, sys
from decimal import Decimal

DOC_VERSION = "1.0"
MAX_FLOWS_PER_FUND = 900   # keeps the document well under 200 KB

BUY = {"PURCHASE", "PURCHASE_SIP", "SWITCH_IN", "SWITCH_IN_MERGER"}   # money in: flow = -|amount|
SELL = {"REDEMPTION", "SWITCH_OUT", "SWITCH_OUT_MERGER"}               # money out: flow = +|amount|
SIGNED = {"REVERSAL"}                                                  # sign as printed: flow = -amount
TAX = {"STT_TAX", "STAMP_DUTY_TAX", "TDS_TAX"}             # always money the investor pays
SKIP = {"DIVIDEND_REINVEST", "SEGREGATION"}                 # no money moves


def f(x):
    return float(x) if x is not None else None


def read_cas(args):
    if args.parsed:
        return json.load(open(args.parsed))
    import casparser
    pw = os.environ.get("CAS_PASSWORD")
    if pw is None:
        import getpass
        pw = getpass.getpass("CAS password: ")
    data = casparser.read_cas_pdf(args.pdf, pw)
    if hasattr(data, "model_dump"):
        data = data.model_dump(by_alias=True, mode="json")
    return json.loads(json.dumps(data, default=str))


def norm_date(s):
    s = str(s).strip()
    for fmt, n in (("%Y-%m-%d", 10), ("%d-%b-%Y", 11), ("%Y-%b-%d", 11), ("%d-%m-%Y", 10), ("%d/%m/%Y", 10)):
        try:
            return dt.datetime.strptime(s[:n], fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError(f"unrecognised date {s!r}")


def plan_of(name):
    n = name.lower()
    if re.search(r"\bdirect\b", n):
        return "direct"
    if re.search(r"\bregular\b", n):
        return "regular"
    return None


def clean_name(name):
    # CAS scheme lines carry codes and notes, e.g. "B205RG-Aditya Birla ... - Direct Growth (Non-Demat) - ISIN: INF..."
    n = re.sub(r"\(.*?(advisor|demat|isin|formerly|erstwhile).*?\)", "", name, flags=re.I)
    n = re.sub(r"-?\s*ISIN\s*:.*$", "", n, flags=re.I)
    n = re.sub(r"\s*\((non[\s-]*demat|non)\)?\s*$", "", n, flags=re.I)   # "(Non-Demat)", sometimes cut to "(Non"
    n = re.sub(r"^[A-Z0-9]{2,10}\s*-\s*", "", n.strip())
    return re.sub(r"\s+", " ", n).strip(" -")[:120]


WORDS_DROP = {"fund", "plan", "option", "growth", "direct", "regular", "the", "of", "and", "&", "-", "india", "scheme", "g"}


def tokens(name):
    t = re.findall(r"[a-z0-9]+", name.lower().replace("&", " and "))
    return {w for w in t if w not in WORDS_DROP}


def flow_of(t, warnings, label):
    typ = str(t.get("type") or "UNKNOWN").upper()
    amt = f(t.get("amount"))
    if typ in SKIP:
        return None
    if typ in TAX:
        return -abs(amt) if amt else None
    if typ in BUY:
        return -abs(amt) if amt else None
    if typ in SELL:
        return abs(amt) if amt else None
    if typ in SIGNED:
        return -amt if amt else None
    if typ == "DIVIDEND_PAYOUT":
        return abs(amt) if amt else None
    if typ in ("GIFT_IN", "GIFT_OUT"):
        units, nav = f(t.get("units")), f(t.get("nav"))
        if units and nav:
            return -units * nav
        warnings.append(f"{label}: a gift transfer on {t.get('date')} has no NAV, left out")
        return None
    if amt:
        warnings.append(f"{label}: a {typ.lower()} entry of ₹{abs(amt):,.0f} on {t.get('date')} was left out (unclear direction)")
    return None


def xirr(flows):
    if len(flows) < 2 or not any(a < 0 for _, a in flows) or not any(a > 0 for _, a in flows):
        return None
    d0 = dt.date.fromisoformat(flows[0][0])
    pts = [((dt.date.fromisoformat(d) - d0).days / 365.0, a) for d, a in flows]
    npv = lambda r: sum(a / (1 + r) ** t for t, a in pts)
    lo, hi = -0.99, 10.0
    flo, fhi = npv(lo), npv(hi)
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = npv(mid)
        if abs(fm) < 0.01:
            return mid
        if fm * flo > 0:
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def load_holdings(path):
    if not path:
        return []
    h = json.load(open(path))
    if isinstance(h, dict):
        h = h.get("holdings", [])
    out = []
    for x in h:
        if not isinstance(x, dict) or x.get("asset_type", "MF") != "MF":
            continue
        out.append({"code": str(x.get("investment_code") or ""), "name": str(x.get("investment") or ""),
                    "units": f(x.get("total_units")) or 0.0, "value": f(x.get("market_value")) or 0.0,
                    "invested": f(x.get("invested_amount")) or 0.0})
    return out


def match(funds, hold):
    """Link CAS funds (with units left) to INDmoney holdings: units within 0.5% and a name overlap,
    else the best clear name match. Each holding is used once."""
    used = set()
    for fd in sorted(funds, key=lambda x: -x["value"]):
        if fd["units"] <= 0:
            continue
        best, score = None, 0.0
        tf = tokens(fd["name"])
        for i, h in enumerate(hold):
            if i in used or (plan_of(h["name"]) and fd["plan"] and plan_of(h["name"]) != fd["plan"]):
                continue
            th = tokens(h["name"])
            sim = len(tf & th) / max(1, len(tf | th))
            unit_ok = h["units"] > 0 and abs(h["units"] - fd["units"]) <= 0.005 * fd["units"]
            # same units alone is not enough (two index funds bought for the same amount at NAV 10
            # can hold identical units); it needs some name overlap too
            if not ((unit_ok and sim >= 0.25) or sim >= 0.6):
                continue
            s = sim + (1.0 if unit_ok else 0.0)
            if s > score:
                best, score = i, s
        if best is not None:
            h = hold[best]
            used.add(best)
            fd["code"] = h["code"]
            fd["indmoney_name"] = h["name"]
            fd["bridge"] = {"units": round(h["units"], 4), "value": round(h["value"], 2), "invested": round(h["invested"], 2)}
            if abs(h["units"] - fd["units"]) > 0.005 * max(fd["units"], 1e-9):
                fd["note"] = (f"Units differ: statement {fd['units']:,.3f}, INDmoney {h['units']:,.3f}. "
                              "A purchase or redemption may be in progress, or the statement is older.")
    return [h for i, h in enumerate(hold) if i not in used and h["value"] > 0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("--parsed")
    ap.add_argument("--holdings")
    ap.add_argument("--member", required=True)
    ap.add_argument("--today", default=dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat())
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-closed", action="store_true", help="keep each sold fund as its own entry")
    args = ap.parse_args()
    if not args.pdf and not args.parsed:
        ap.error("give the CAS PDF (or --parsed JSON)")

    cas = read_cas(args)
    ftype = str(cas.get("file_type", "UNKNOWN")).upper()
    ctype = str(cas.get("cas_type", "UNKNOWN")).upper()
    if ftype not in ("CAMS", "KFINTECH"):
        sys.exit(f"STOP: this is a {ftype} statement. Only the CAMS or KFintech consolidated statement is supported.")
    if ctype != "DETAILED":
        sys.exit("STOP: this is a Summary statement. Ask for the Detailed one (it lists every transaction).")
    period = cas.get("statement_period") or {}
    p_from, p_to = norm_date(period.get("from")), norm_date(period.get("to"))
    warnings = [str(w)[:200] for w in (cas.get("parse_warnings") or [])][:20]

    by_isin = {}
    for folio in cas.get("folios") or []:
        for s in folio.get("schemes") or []:
            name = clean_name(s.get("scheme") or "")
            key = s.get("isin") or name.lower()
            fd = by_isin.get(key)
            if not fd:
                fd = by_isin[key] = {"name": name, "isin": s.get("isin"), "amfi": s.get("amfi"),
                                     "plan": plan_of(name), "units": 0.0, "value": 0.0, "nav": None,
                                     "value_date": None, "flows": {}, "code": None, "bridge": None,
                                     "opening_units": 0.0}
            val = s.get("valuation") or {}
            fd["units"] += f(s.get("close")) or 0.0
            fd["value"] += f(val.get("value")) or 0.0
            fd["nav"] = f(val.get("nav")) or fd["nav"]
            if val.get("date"):
                fd["value_date"] = norm_date(val["date"])
            fd["opening_units"] += f(s.get("open")) or 0.0
            for t in s.get("transactions") or []:
                a = flow_of(t, warnings, name)
                if a:
                    d = norm_date(t["date"])
                    fd["flows"][d] = fd["flows"].get(d, 0.0) + a

    funds, notes = [], []
    for fd in by_isin.values():
        flows = sorted((d, round(a, 2)) for d, a in fd["flows"].items() if abs(a) >= 0.01)
        if fd["opening_units"] > 0.001:
            notes.append(f"{fd['name']}: the statement starts with {fd['opening_units']:,.3f} units already held, "
                         f"so purchases before {p_from} are missing. Request the statement from 1990 for full history.")
            fd["note"] = "Statement starts after the first purchase: XIRR incomplete."
        if not flows and fd["units"] <= 0:
            continue
        if len(flows) > MAX_FLOWS_PER_FUND:   # fold the oldest into monthly totals
            old, keep = flows[:-MAX_FLOWS_PER_FUND // 2], flows[-MAX_FLOWS_PER_FUND // 2:]
            months = {}
            for d, a in old:
                months[d[:7] + "-15"] = months.get(d[:7] + "-15", 0.0) + a
            flows = sorted(months.items()) + keep
        fd["flows"] = [[d, a] for d, a in flows]
        fd["units"] = round(fd["units"], 4)
        fd["value"] = round(fd["value"], 2)
        funds.append(fd)

    hold = load_holdings(args.holdings)
    unmatched = match(funds, hold) if hold else []

    out_funds = []
    for fd in sorted(funds, key=lambda x: (-x["value"], x["name"])):
        fl = [tuple(x) for x in fd["flows"]]
        end_d = fd["value_date"] or p_to
        x = xirr(sorted(fl + ([(end_d, fd["value"])] if fd["value"] > 0 else []))) if fl else None
        o = {"name": fd["name"], "isin": fd["isin"], "amfi": fd["amfi"], "plan": fd["plan"],
             "code": fd["code"], "first": fl[0][0] if fl else None, "units": fd["units"],
             "value": fd["value"], "nav": fd["nav"], "value_date": fd["value_date"],
             "xirr_at_statement": round(x, 4) if x is not None else None,
             "bridge": fd["bridge"], "flows": fd["flows"]}
        if fd.get("note"):
            o["note"] = fd["note"][:200]
        out_funds.append(o)

    # Funds sold in full are kept as one entry with their cash flows netted by day: the dashboard shows them as one
    # row anyway, the totals and XIRR are unchanged, and the document stays small (a statement can list 100+ funds).
    closed = [o for o in out_funds if o["value"] <= 0]
    if len(closed) > 1 and not args.keep_closed:
        by = {}
        for o in closed:
            for d, a in o["flows"]:
                by[d] = by.get(d, 0.0) + a
        net = [[d, round(a, 2)] for d, a in sorted(by.items()) if abs(a) >= 1]
        firsts = sorted(o["first"] for o in closed if o["first"])
        x = xirr([tuple(v) for v in net])
        out_funds = [o for o in out_funds if o["value"] > 0] + [{
            "name": "Funds you've sold", "closed": True, "count": len(closed), "isin": None, "amfi": None, "plan": None,
            "code": None, "first": firsts[0] if firsts else None, "units": 0, "value": 0, "nav": None, "value_date": None,
            "xirr_at_statement": round(x, 4) if x is not None else None, "bridge": None, "flows": net,
            "names": sorted(o["name"][:60] for o in closed)[:150]}]

    all_fl = sorted([tuple(x) for o in out_funds for x in o["flows"]] +
                    [((o["value_date"] or p_to), o["value"]) for o in out_funds if o["value"] > 0])
    tx = xirr(all_fl)
    doc = {"member": args.member, "version": DOC_VERSION,
           "statement": {"from": p_from, "to": p_to, "source": ftype, "type": ctype},
           "imported": dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(timespec="seconds"),
           "bridge_date": args.today if hold else None,
           "funds": out_funds,
           "not_in_statement": [{"code": h["code"], "name": h["name"][:120], "value": round(h["value"], 2)} for h in unmatched],
           "xirr_at_statement": round(tx, 4) if tx is not None else None,
           "warnings": (warnings + notes)[:30]}
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if len(raw.encode()) > 190_000:
        sys.exit(f"STOP: document is {len(raw.encode())//1024} KB, over the 190 KB limit.")
    open(args.out, "w").write(raw)

    # Plain summary for the chat
    L = lambda v: f"₹{v/1e5:,.2f} L"
    pct = lambda r: "—" if r is None else f"{r*100:+.1f}%"
    print(f"{ftype} detailed statement {p_from} to {p_to}: {len(out_funds)} funds "
          f"({sum(1 for o in out_funds if o['value'] > 0)} held now).")
    for o in out_funds:
        put = -sum(a for _, a in o["flows"] if a < 0)
        took = sum(a for _, a in o["flows"] if a > 0)
        link = "linked to INDmoney" if o["code"] else (f"{o['count']} funds, sold" if o.get("closed") else "closed" if o["value"] <= 0 else "NOT found in INDmoney")
        print(f"- {o['name']}: since {o['first']}, put in {L(put)}, taken out {L(took)}, value {L(o['value'])}, "
              f"XIRR {pct(o['xirr_at_statement'])} ({link})" + (f" — {o['note']}" if o.get("note") else ""))
    print(f"All funds: XIRR {pct(tx)} a year, as of {p_to}.")
    for h in doc["not_in_statement"]:
        print(f"! In INDmoney but not in this statement: {h['name']} ({L(h['value'])})")
    for w in doc["warnings"]:
        print("! " + w)
    print(f"Document: {args.out} ({len(raw.encode())//1024} KB)")


if __name__ == "__main__":
    main()
