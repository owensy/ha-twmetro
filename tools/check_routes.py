import re, math, sys
t = open(sys.argv[1], encoding='utf-8').read()
pos = {n: (float(la), float(lo)) for c, n, lo, la in re.findall(r'<Placemark id="(\w+)".*?<td>(.*?)</td>.*?<coordinates>([-\d.]+),([-\d.]+)', t, re.S)}
sys.path.insert(0, sys.argv[2])
from routes import LINES
def km(a, b):
    (la1, lo1), (la2, lo2) = pos[a], pos[b]
    x = math.radians(lo2 - lo1) * math.cos(math.radians((la1 + la2) / 2)); y = math.radians(la2 - la1)
    return 6371 * math.hypot(x, y)
for name, seq in LINES.items():
    missing = [s for s in seq if s not in pos]
    print(name, len(seq), 'missing:', missing)
    for a, b in zip(seq, seq[1:]):
        d = km(a, b)
        print(f"  {a:>20} -> {b:<20} {d:5.2f} km{'   <-- check' if d > 2.6 or d < 0.3 else ''}")
