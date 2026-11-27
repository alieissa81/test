"""Sample customer-service data generator (made-up numbers for demo dashboards).

  python3 generate.py build          # weekly_totals.json -> weekly_by_channel.json
  python3 generate.py append         # adds the next week to both files
"""
import json, random, sys, datetime

CH = {  # share, csat off, sla off, fcr off, frt mult, aht mult
    "Email":     (0.32, -1.5, -5.0, -6.0, 2.40, 1.10),
    "Live chat": (0.36,  3.5,  5.5,  4.0, 0.04, 0.80),
    "Phone":     (0.18,  1.8,  1.0,  8.0, 0.07, 1.30),
    "Web form":  (0.10, -2.5, -3.0, -8.0, 2.00, 1.00),
    "Social":    (0.04, -5.0, -7.0, -10.0, 0.90, 0.70),
}
KEYS = ["csat_pct", "sla_met_pct", "fcr_pct"]

def split_int(total, shares):
    raw = [total * s for s in shares]
    out = [int(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: raw[i] - out[i], reverse=True)[: total - sum(out)]:
        out[i] += 1
    return out

def split_week(t, rng, week_index):
    names = list(CH)
    sh = [CH[n][0] * (1 + rng.uniform(-0.05, 0.05)) for n in names]
    sh[1] += 0.004 * week_index  # chat grows
    s = sum(sh); sh = [x / s for x in sh]
    created = split_int(t["tickets_created"], sh)
    resolved = split_int(t["tickets_resolved"], sh)
    backlog = split_int(t["backlog_end"], sh)
    w = [r / t["tickets_resolved"] for r in resolved]
    rows = [dict(week_start=t["week_start"], channel=n, tickets_created=created[i],
                 tickets_resolved=resolved[i], backlog_end=backlog[i]) for i, n in enumerate(names)]
    for k, col in zip(KEYS, (1, 2, 3)):
        off = [CH[n][col] + rng.uniform(-0.6, 0.6) for n in names]
        m = sum(o * wi for o, wi in zip(off, w))
        for i, r in enumerate(rows):
            r[k] = round(min(99.5, t[k] + off[i] - m), 1)
    for k, col in (("first_response_min", 4), ("handle_time_min", 5)):
        mult = [CH[n][col] * rng.uniform(0.94, 1.06) for n in names]
        m = sum(x * wi for x, wi in zip(mult, w))
        for i, r in enumerate(rows):
            r[k] = round(t[k] * mult[i] / m, 1)
    return rows

def build():
    totals = json.load(open("weekly_totals.json"))
    rng = random.Random(7)
    rows = [r for i, t in enumerate(totals) for r in split_week(t, rng, i)]
    json.dump(rows, open("weekly_by_channel.json", "w"), indent=0)
    print(len(rows), "rows")

def append():
    totals = json.load(open("weekly_totals.json"))
    last = totals[-1]
    i = len(totals)
    rng = random.Random(1000 + i)
    d = datetime.date.fromisoformat(last["week_start"]) + datetime.timedelta(weeks=1)
    created = int(last["tickets_created"] * rng.uniform(1.0, 1.04))
    resolved = int(created * rng.uniform(1.01, 1.04))
    t = dict(week_start=d.isoformat(), tickets_created=created, tickets_resolved=resolved,
             backlog_end=max(150, last["backlog_end"] + created - resolved),
             first_response_min=round(last["first_response_min"] * rng.uniform(0.94, 1.0), 1),
             csat_pct=round(min(92, last["csat_pct"] + rng.uniform(0.1, 0.6)), 1),
             sla_met_pct=round(min(96, last["sla_met_pct"] + rng.uniform(0.1, 0.6)), 1),
             fcr_pct=round(last["fcr_pct"] + rng.uniform(-0.8, 1.2), 1),
             handle_time_min=round(last["handle_time_min"] + rng.uniform(-0.3, 0.2), 1))
    totals.append(t)
    json.dump(totals, open("weekly_totals.json", "w"), indent=0)
    rows = json.load(open("weekly_by_channel.json"))
    rows += split_week(t, rng, i)
    json.dump(rows, open("weekly_by_channel.json", "w"), indent=0)
    print("added week", t)

{"build": build, "append": append}[sys.argv[1]]()
