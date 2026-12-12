"""Run the prediction against a saved live map sample: python tools/try_predict.py sample.kml Hebburn"""
import sys, types, importlib, os
from datetime import datetime
from datetime import timezone  # UK time is UTC in winter; Windows has no tzdata
pkg_dir = os.path.join(os.path.dirname(__file__), "..", "custom_components", "twmetro")
pkg = types.ModuleType("twmetro"); pkg.__path__ = [pkg_dir]; sys.modules["twmetro"] = pkg
feed = importlib.import_module("twmetro.feed")
kml = open(sys.argv[1], encoding="utf-8").read()
station = sys.argv[2]
trains = feed.parse_trains(kml)
stamp = os.path.basename(sys.argv[1])[:6]
now = datetime.now(timezone.utc)
if stamp.isdigit():
    now = now.replace(hour=int(stamp[:2]), minute=int(stamp[2:4]), second=int(stamp[4:6]), microsecond=0)
hops = feed.HopLearner()
hops.observe(trains, now)
print("now", now.strftime("%H:%M:%S"), "trains", len(trains), "unplaced", [t.last_seen for t in trains if not t.station])
print("platforms", feed.station_platforms(station))
for a in feed.predict(trains, station, now, hops):
    print(f"  P{a.platform} {a.line:6} {a.destination:14} {a.due:%H:%M} in {round((a.due-now).total_seconds()/60):>2} min  {a.stops_away:>2} stops  est={a.estimated}  [{a.train}] {a.last_seen}")
