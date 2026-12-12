from datetime import datetime, timezone

from twmetro.feed import HopLearner, parse_alerts, parse_trains, predict, station_platforms
from twmetro.routes import HOP_MINUTES, LINES


def placemark(num, last_seen, eta_station, eta, destination):
    return (
        f'<Placemark id="{num}"><ExtendedData><Data name="details"><value><![CDATA['
        "<table><tbody><tr>"
        f'<td data-title="Train running number">{num}</td>'
        f'<td data-title="Last seen">{last_seen}</td>'
        f'<td data-title="{eta_station} ETA">{eta}</td>'
        f'<td data-title="Destination">{destination}</td>'
        "</tr></tbody></table>]]></value></Data></ExtendedData></Placemark>"
    )


def kml(*marks):
    return '<?xml version="1.0"?><kml><Document>' + "".join(marks) + "</Document></kml>"


NOW = datetime(2026, 12, 12, 16, 0, 0, tzinfo=timezone.utc)


def test_routes_have_hop_times_for_every_hop():
    for seq in LINES.values():
        for a, b in zip(seq, seq[1:]):
            assert (a, b) in HOP_MINUTES or (b, a) in HOP_MINUTES, (a, b)


def test_parse_train():
    trains = parse_trains(kml(placemark("123", "Departed Hebburn platform 2 at 15:58", "Pelaw", "16:02", "St James")))
    t = trains[0]
    assert (t.number, t.state, t.station, t.platform, t.seen_at) == ("123", "Departed", "Hebburn", 2, "15:58")
    assert (t.eta_station, t.eta, t.destination) == ("Pelaw", "16:02", "St James")


def test_multi_word_state_and_apostrophe():
    t = parse_trains(kml(placemark("1", "Ready to start St Peter&#39;s platform 1 at 15:59", "St Peter&#39;s", "Arrived", "South Hylton")))[0]
    assert (t.state, t.station) == ("Ready to start", "St Peter's")


def test_junction_counts_as_just_past_station():
    t = parse_trains(kml('<Placemark id="105"><ExtendedData><Data name="details"><value><![CDATA[<table><tbody><tr>'
                         '<td data-title="Last seen">Approaching Pelaw Junction platform 1 at 16:02</td>'
                         '<td data-title="Destination">South Hylton</td></tr></tbody></table>]]></value></Data></ExtendedData></Placemark>'))[0]
    assert (t.state, t.station, t.platform) == ("Departed", "Pelaw", 1)


def test_uses_feed_eta_for_next_station():
    trains = parse_trains(kml(placemark("126", "Approaching Hebburn platform 1 at 15:59", "Hebburn", "16:01", "South Shields")))
    arrivals = predict(trains, "Hebburn", NOW, HopLearner())
    first = arrivals[0]
    assert first.platform == 1 and first.due.strftime("%H:%M") == "16:01" and not first.estimated


def test_walks_ahead_and_turns_round_at_end_of_line():
    trains = parse_trains(kml(placemark("124", "Departed Tyne Dock platform 1 at 15:59", "Chichester", "16:01", "South Shields")))
    arrivals = predict(trains, "Hebburn", NOW, HopLearner())
    # Heading away from Hebburn, it reaches South Shields, turns and comes back on platform 2.
    assert [a.platform for a in arrivals] == [2]
    assert arrivals[0].destination == "St James" and arrivals[0].estimated


def test_short_working_stops_at_destination():
    trains = parse_trains(kml(placemark("9", "Departed Felling platform 1 at 15:59", "Heworth", "16:01", "Pelaw")))
    assert predict(trains, "Hebburn", NOW, HopLearner()) == []


def test_monument_low_level_platforms():
    trains = parse_trains(kml(placemark("133", "Departed St James platform 1 at 15:59", "Monument", "16:00", "South Shields")))
    arrivals = predict(trains, "Monument", NOW, HopLearner())
    assert arrivals[0].platform == 3


def test_station_platforms():
    assert station_platforms("Hebburn") == {1: ["South Shields"], 2: ["St James"]}
    assert set(station_platforms("Monument")) == {1, 2, 3, 4}
    assert station_platforms("Airport") == {1: ["South Hylton"]}


def test_hop_learner():
    hops = HopLearner()
    trains = parse_trains(kml(placemark("1", "Departed Hebburn platform 2 at 15:58", "Pelaw", "16:02", "St James")))
    hops.observe(trains, NOW)
    assert 4 <= hops.minutes("Hebburn", "Pelaw") <= 5


def test_alerts():
    text = kml('<Placemark id="a1"><name>Lift out of order</name><ExtendedData><Data name="details"><value><![CDATA['
               "<p>The lift at Hebburn is &amp; will be out of order.</p>]]></value></Data></ExtendedData></Placemark>")
    assert parse_alerts(text) == ["Lift out of order - The lift at Hebburn is & will be out of order."]


def test_train_waiting_at_end_of_line_with_old_destination():
    trains = parse_trains(kml(placemark("126", "Ready to start South Shields platform 2 at 15:59", "South Shields", "Arrived", "South Shields")))
    arrivals = predict(trains, "Hebburn", NOW, HopLearner())
    assert [(a.platform, a.destination) for a in arrivals] == [(2, "St James")]
