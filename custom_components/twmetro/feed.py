"""Read the Nexus live map feeds and predict arrivals at a station.

The live map lists every train in service with where it was last seen
("Departed Hebburn platform 2 at 15:58"), its destination and an ETA for one
nearby station. It does not give departure boards, so arrivals further ahead
are worked out by walking each train along its line, adding the usual time
between stations. This module has no Home Assistant imports so it can be
tested on its own.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import html
import re

from .routes import HOP_MINUTES, LINES, platform_for

DEFAULT_HOP_MINUTES = 2.0
TURNAROUND_MINUTES = 6.0
HORIZON_MINUTES = 90

ALL_STATIONS: list[str] = sorted({s for seq in LINES.values() for s in seq})
LINE_ENDS: set[str] = {end for seq in LINES.values() for end in (seq[0], seq[-1])}
_STATIONS_LONGEST_FIRST = sorted(ALL_STATIONS, key=len, reverse=True)

_PLACEMARK = re.compile(r'<Placemark id="([^"]*)">(.*?)</Placemark>', re.S)
_CDATA = re.compile(r"<!\[CDATA\[(.*?)\]\]>", re.S)
_CELL = re.compile(r'<td data-title="([^"]*)">(.*?)</td>', re.S)
_TAG = re.compile(r"<[^>]+>")
_TIME = re.compile(r"^(\d{1,2}):(\d{2})$")


@dataclass
class Train:
    """One train as the live map reports it."""

    number: str
    state: str  # e.g. "Departed", "Approaching", "Arrived", "Ready to start"
    station: str | None  # station it was last seen at
    platform: int | None
    seen_at: str | None  # "HH:MM"
    eta_station: str | None
    eta: str | None  # "HH:MM" or "Arrived"
    destination: str
    last_seen: str  # the raw text


@dataclass
class Arrival:
    """A predicted arrival at the chosen station."""

    train: str
    destination: str
    platform: int
    line: str
    due: datetime
    estimated: bool  # False when the live map gave this station's ETA itself
    last_seen: str
    stops_away: int


@dataclass
class HopLearner:
    """Keeps a running average of how long each hop really takes."""

    learned: dict[tuple[str, str], float] = field(default_factory=dict)

    def minutes(self, a: str, b: str) -> float:
        if (a, b) in self.learned:
            return self.learned[(a, b)]
        return HOP_MINUTES.get((a, b)) or HOP_MINUTES.get((b, a)) or DEFAULT_HOP_MINUTES

    def observe(self, trains: list[Train], now: datetime) -> None:
        """Learn from trains that just left a station with an ETA for the next."""
        for t in trains:
            if t.state != "Departed" or not t.station or not t.eta_station:
                continue
            if not _adjacent(t.station, t.eta_station):
                continue
            dep = _clock(t.seen_at, now)
            arr = _clock(t.eta, now)
            if dep is None or arr is None:
                continue
            mins = (arr - dep).total_seconds() / 60
            if not 0.5 <= mins <= 12:
                continue
            key = (t.station, t.eta_station)
            # Times are whole minutes, so smooth heavily. Add a little for the
            # stop itself, because the ETA is arrival and hops count arrival
            # to arrival.
            sample = mins + 0.4
            old = self.learned.get(key)
            self.learned[key] = sample if old is None else old * 0.8 + sample * 0.2


def _text(fragment: str) -> str:
    return " ".join(html.unescape(_TAG.sub(" ", fragment)).split())


def parse_trains(kml: str) -> list[Train]:
    """Parse traindirections.kml into trains."""
    trains: list[Train] = []
    for number, body in _PLACEMARK.findall(kml):
        cdata = _CDATA.search(body)
        if not cdata:
            continue
        cells = [(html.unescape(k), _text(v)) for k, v in _CELL.findall(cdata.group(1))]
        last_seen = destination = ""
        eta_station = eta = None
        for key, value in cells:
            if key == "Last seen":
                last_seen = value
            elif key == "Destination":
                destination = value
            elif key.endswith(" ETA"):
                eta_station, eta = key[: -len(" ETA")], value
        state, station, platform, seen_at = _split_last_seen(last_seen)
        if station is None and eta_station in ALL_STATIONS:
            # Seen somewhere that isn't a station, such as Pelaw Junction:
            # treat it as approaching the station it has an ETA for. Platform
            # numbers there don't follow the usual pattern, so drop it and let
            # the destination decide the direction.
            state, station, platform = "Approaching", eta_station, None
        trains.append(
            Train(
                number=html.unescape(number),
                state=state,
                station=station,
                platform=platform,
                seen_at=seen_at,
                eta_station=eta_station,
                eta=eta,
                destination=destination,
                last_seen=last_seen,
            )
        )
    return trains


def _split_last_seen(text: str) -> tuple[str, str | None, int | None, str | None]:
    """Split "Departed Hebburn platform 2 at 15:58" into its parts."""
    for name in _STATIONS_LONGEST_FIRST:
        marker = f" {name} platform "
        pos = text.find(marker)
        if pos < 0:
            continue
        state = text[:pos].strip()
        rest = text[pos + len(marker) :]
        m = re.match(r"(\d+)(?: at (\d{1,2}:\d{2}))?", rest)
        if m:
            return state, name, int(m.group(1)), m.group(2)
        return state, name, None, None
    # Somewhere that isn't a station but is named after one, such as
    # "Approaching Pelaw Junction platform 1 at 16:02": count it as just past
    # that station.
    m = re.match(r"^(.*?) platform (\d+)(?: at (\d{1,2}:\d{2}))?$", text)
    if m:
        place = f" {m.group(1)} "
        for name in _STATIONS_LONGEST_FIRST:
            if f" {name} " in place:
                return "Departed", name, int(m.group(2)), m.group(3)
    return text, None, None, None


def parse_alerts(kml: str) -> list[str]:
    """Return the text of each service alert in alerts.kml."""
    alerts: list[str] = []
    for _id, body in _PLACEMARK.findall(kml):
        parts = [_text(c) for c in _CDATA.findall(body)]
        name = re.search(r"<name>(.*?)</name>", body, re.S)
        if name:
            parts.insert(0, _text(name.group(1)))
        message = " - ".join(p for p in parts if p)
        if message and message not in alerts:
            alerts.append(message)
    return alerts


def _clock(value: str | None, now: datetime) -> datetime | None:
    """Turn "HH:MM" into a datetime near now (the feed uses UK time)."""
    if not value:
        return None
    m = _TIME.match(value)
    if not m:
        return None
    t = now.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
    if t - now > timedelta(hours=12):
        t -= timedelta(days=1)
    elif now - t > timedelta(hours=12):
        t += timedelta(days=1)
    return t


def _adjacent(a: str, b: str) -> bool:
    for seq in LINES.values():
        for i in range(len(seq) - 1):
            if {seq[i], seq[i + 1]} == {a, b}:
                return True
    return False


def _positions(train: Train) -> list[tuple[str, int, bool]]:
    """Where the train is: (line, index, forward) for each reading that fits."""
    if not train.station:
        return []
    found: list[tuple[str, int, bool]] = []
    for line, seq in LINES.items():
        for i, name in enumerate(seq):
            if name != train.station:
                continue
            low_level = line == "Yellow" and i == 1
            if train.platform in (3, 4) and not low_level:
                continue
            if train.platform in (1, 2) and low_level:
                continue
            if train.platform in (1, 3):
                directions = [True]
            elif train.platform in (2, 4):
                directions = [False]
            else:
                directions = [True, False]
            for forward in directions:
                found.append((line, i, forward))
    if len(found) <= 1:
        return found
    # A station on both lines: prefer the line the destination is on, ahead.
    ahead = [p for p in found if _ahead(p, train.destination) is not None]
    if ahead:
        return ahead
    on_line = [p for p in found if train.destination in LINES[p[0]]]
    return on_line or found


def _ahead(pos: tuple[str, int, bool], station: str) -> int | None:
    """Index of the next `station` ahead of pos on its line, if any."""
    line, i, forward = pos
    seq = LINES[line]
    rng = range(i, len(seq)) if forward else range(i, -1, -1)
    for k in rng:
        if seq[k] == station:
            return k
    return None


def predict(
    trains: list[Train],
    station: str,
    now: datetime,
    hops: HopLearner,
) -> list[Arrival]:
    """Predict arrivals at `station`, soonest first."""
    best: dict[tuple[str, int], Arrival] = {}
    for train in trains:
        if (
            train.destination == train.station
            and train.state != "Departed"
            and train.station not in LINE_ENDS
        ):
            continue  # a short working that ends here
        for line, i, forward in _positions(train):
            for arrival in _walk(train, line, i, forward, station, now, hops):
                key = (arrival.train, arrival.platform)
                if key not in best or arrival.due < best[key].due:
                    best[key] = arrival
    arrivals = [a for a in best.values() if a.due - now <= timedelta(minutes=HORIZON_MINUTES)]
    arrivals.sort(key=lambda a: a.due)
    return arrivals


def _walk(
    train: Train,
    line: str,
    i: int,
    forward: bool,
    station: str,
    now: datetime,
    hops: HopLearner,
) -> list[Arrival]:
    seq = LINES[line]
    step = 1 if forward else -1
    seen = _clock(train.seen_at, now)

    # Time the train reaches (or reached) seq[i], and where we start walking.
    if train.state == "Departed":
        k = i + step
        if not 0 <= k < len(seq):
            return []
        eta = _clock(train.eta, now) if train.eta_station == seq[k] else None
        if eta is not None:
            t, from_feed_at = eta, k
        else:
            base = seen or now
            t, from_feed_at = base + timedelta(minutes=hops.minutes(seq[i], seq[k]) - 0.4), None
            t = max(t, now)
    else:
        k = i
        eta = _clock(train.eta, now) if train.eta_station == seq[k] else None
        if train.state == "Approaching":
            t = eta if eta is not None else now + timedelta(seconds=30)
        else:  # Arrived, Ready to start, or anything else: it's there now
            t = now
        from_feed_at = k if eta is not None or train.eta == "Arrived" else None
        t = max(t, now)

    dest = train.destination if train.destination in seq else None
    heading = train.destination
    if dest is not None and dest == seq[k] and k in (0, len(seq) - 1):
        # Waiting at the end of the line, still showing the trip it just
        # finished. It's about to head back the other way.
        dest = None
        heading = seq[-1] if forward else seq[0]
    stop_at = _ahead((line, k, forward), dest) if dest else None
    out: list[Arrival] = []
    stops = 0
    turned = False

    def add(estimated: bool) -> None:
        out.append(
            Arrival(
                train=train.number,
                destination=heading,
                platform=platform_for(line, k, forward),
                line=line,
                due=t,
                estimated=estimated,
                last_seen=train.last_seen,
                stops_away=stops,
            )
        )

    while True:
        if seq[k] == station and not (k == i and train.state == "Departed"):
            add(from_feed_at != k)
        if stop_at is not None and k == stop_at and k not in (0, len(seq) - 1):
            break  # a short working ends here
        nxt = k + step
        if not 0 <= nxt < len(seq):
            # End of the line: trains turn round and head back. Only follow
            # one turn, and say where the return trip is going.
            if turned:
                break
            turned = True
            forward, step = not forward, -step
            back_to = _ahead((line, k + step, forward), dest) if dest and dest != seq[k] else None
            stop_at = back_to
            heading = seq[back_to] if back_to is not None else (seq[-1] if forward else seq[0])
            t += timedelta(minutes=TURNAROUND_MINUTES)
            if seq[k] == station:
                add(True)  # leaving from the end of the line, where we are
            nxt = k + step
        t += timedelta(minutes=hops.minutes(seq[k], seq[nxt]))
        k = nxt
        stops += 1
        if t - now > timedelta(minutes=HORIZON_MINUTES):
            break
    return out


def station_platforms(station: str) -> dict[int, list[str]]:
    """Platforms at a station that trains arrive at, with where they head."""
    platforms: dict[int, list[str]] = {}
    for line, seq in LINES.items():
        for i, name in enumerate(seq):
            if name != station:
                continue
            for forward in (True, False):
                towards = seq[-1] if forward else seq[0]
                if towards == station:
                    continue
                p = platform_for(line, i, forward)
                platforms.setdefault(p, [])
                if towards not in platforms[p]:
                    platforms[p].append(towards)
    return dict(sorted(platforms.items()))
