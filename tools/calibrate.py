"""Work out minutes per hop from live map samples and print a HOP_MINUTES table.

python tools/calibrate.py <metrostations.kml> <sample.kml>...
Hops not seen in the samples are filled in from distance with a fitted line.
"""
import importlib, math, os, re, sys, types
from collections import defaultdict
from datetime import datetime, timezone

pkg = types.ModuleType("twmetro"); pkg.__path__ = [os.path.join(os.path.dirname(__file__), "..", "custom_components", "twmetro")]
sys.modules["twmetro"] = pkg
feed = importlib.import_module("twmetro.feed")
LINES = importlib.import_module("twmetro.routes").LINES

st = open(sys.argv[1], encoding="utf-8").read()
pos = {n: (float(la), float(lo)) for c, n, lo, la in re.findall(r'<Placemark id="(\w+)".*?<td>(.*?)</td>.*?<coordinates>([-\d.]+),([-\d.]+)', st, re.S)}
def km(a, b):
    (la1, lo1), (la2, lo2) = pos[a], pos[b]
    return 6371 * math.hypot(math.radians(lo2 - lo1) * math.cos(math.radians((la1 + la2) / 2)), math.radians(la2 - la1))

events = defaultdict(dict)  # (train, kind) -> {station: minutes since midnight}
for f in sys.argv[2:]:
    for t in feed.parse_trains(open(f, encoding="utf-8").read()):
        if t.seen_at and t.station and t.state in ("Arrived", "Departed"):
            h, m = map(int, t.seen_at.split(":"))
            events[(t.number, t.state)].setdefault(t.station, h * 60 + m)

obs = defaultdict(list)
for (train, kind), times in events.items():
    for seq in LINES.values():
        for a, b in zip(seq, seq[1:]):
            if a in times and b in times:
                d = abs(times[b] - times[a])
                if 0 < d <= 10:
                    obs[frozenset((a, b))].append(d)

pairs = [(km(*tuple(k)), sum(v) / len(v)) for k, v in obs.items() if len(k) == 2]
n = len(pairs)
mx = sum(p[0] for p in pairs) / n; my = sum(p[1] for p in pairs) / n
b = sum((x - mx) * (y - my) for x, y in pairs) / sum((x - mx) ** 2 for x, _ in pairs)
a = my - b * mx
print(f"# {n} hops observed; fitted minutes = {a:.2f} + {b:.2f} * km", file=sys.stderr)

out = {}
for seq in LINES.values():
    for x, y in zip(seq, seq[1:]):
        if (x, y) in out or (y, x) in out:
            continue
        fit = a + b * km(x, y)
        seen = obs.get(frozenset((x, y)))
        val = (sum(seen) + 2 * fit) / (len(seen) + 2) if seen else fit  # one odd sighting (a held train) shouldn't dominate
        out[(x, y)] = round(max(1.0, val), 1)
print("HOP_MINUTES: dict[tuple[str, str], float] = {")
for (x, y), v in out.items():
    print(f"    ({x!r}, {y!r}): {v},")
print("}")
