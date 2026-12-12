"""Station order of the Tyne and Wear Metro lines.

Each line is listed in its "forward" direction. Trains running forward use
platform 1 (platform 3 at Monument's low-level station); trains running the
other way use platform 2 (platform 4 at Monument's low level).
"""

from __future__ import annotations

GREEN = "Green"
YELLOW = "Yellow"

LINES: dict[str, list[str]] = {
    GREEN: [
        "Airport", "Callerton Parkway", "Bank Foot", "Kingston Park", "Fawdon",
        "Wansbeck Road", "Regent Centre", "South Gosforth", "Ilford Road",
        "West Jesmond", "Jesmond", "Haymarket", "Monument", "Central Station",
        "Gateshead", "Gateshead Stadium", "Felling", "Heworth", "Pelaw",
        "Fellgate", "Brockley Whins", "East Boldon", "Seaburn",
        "Stadium of Light", "St Peter's", "Sunderland", "Park Lane",
        "University", "Millfield", "Pallion", "South Hylton",
    ],
    YELLOW: [
        "St James", "Monument", "Manors", "Byker", "Chillingham Road",
        "Walkergate", "Wallsend", "Hadrian Road", "Howdon", "Percy Main",
        "Meadow Well", "North Shields", "Tynemouth", "Cullercoats",
        "Whitley Bay", "Monkseaton", "West Monkseaton", "Shiremoor",
        "Northumberland Park", "Palmersville", "Benton", "Four Lane Ends",
        "Longbenton", "South Gosforth", "Ilford Road", "West Jesmond",
        "Jesmond", "Haymarket", "Monument", "Central Station", "Gateshead",
        "Gateshead Stadium", "Felling", "Heworth", "Pelaw", "Hebburn",
        "Jarrow", "Bede", "Simonside", "Tyne Dock", "Chichester",
        "South Shields",
    ],
}

# Index of Monument's low-level stop (platforms 3 and 4) on the Yellow line.
MONUMENT_LOW_LEVEL = (YELLOW, 1)


def platform_for(line: str, index: int, forward: bool) -> int:
    """Return the platform a train uses at LINES[line][index]."""
    if (line, index) == MONUMENT_LOW_LEVEL:
        return 3 if forward else 4
    return 1 if forward else 2

# Typical minutes from arriving at one station to arriving at the next,
# filled in from live map samples. Learned live while running.
HOP_MINUTES: dict[tuple[str, str], float] = {
    ('Airport', 'Callerton Parkway'): 4.0,
    ('Callerton Parkway', 'Bank Foot'): 3.4,
    ('Bank Foot', 'Kingston Park'): 2.0,
    ('Kingston Park', 'Fawdon'): 2.7,
    ('Fawdon', 'Wansbeck Road'): 1.4,
    ('Wansbeck Road', 'Regent Centre'): 2.1,
    ('Regent Centre', 'South Gosforth'): 2.1,
    ('South Gosforth', 'Ilford Road'): 2.4,
    ('Ilford Road', 'West Jesmond'): 1.7,
    ('West Jesmond', 'Jesmond'): 2.8,
    ('Jesmond', 'Haymarket'): 2.0,
    ('Haymarket', 'Monument'): 1.7,
    ('Monument', 'Central Station'): 1.6,
    ('Central Station', 'Gateshead'): 2.5,
    ('Gateshead', 'Gateshead Stadium'): 2.2,
    ('Gateshead Stadium', 'Felling'): 2.0,
    ('Felling', 'Heworth'): 2.0,
    ('Heworth', 'Pelaw'): 1.6,
    ('Pelaw', 'Fellgate'): 3.7,
    ('Fellgate', 'Brockley Whins'): 2.2,
    ('Brockley Whins', 'East Boldon'): 3.3,
    ('East Boldon', 'Seaburn'): 3.4,
    ('Seaburn', 'Stadium of Light'): 2.1,
    ('Stadium of Light', "St Peter's"): 1.8,
    ("St Peter's", 'Sunderland'): 1.9,
    ('Sunderland', 'Park Lane'): 1.7,
    ('Park Lane', 'University'): 1.8,
    ('University', 'Millfield'): 1.5,
    ('Millfield', 'Pallion'): 2.2,
    ('Pallion', 'South Hylton'): 3.0,
    ('St James', 'Monument'): 1.8,
    ('Monument', 'Manors'): 1.8,
    ('Manors', 'Byker'): 2.8,
    ('Byker', 'Chillingham Road'): 2.5,
    ('Chillingham Road', 'Walkergate'): 1.7,
    ('Walkergate', 'Wallsend'): 2.2,
    ('Wallsend', 'Hadrian Road'): 2.1,
    ('Hadrian Road', 'Howdon'): 2.9,
    ('Howdon', 'Percy Main'): 2.3,
    ('Percy Main', 'Meadow Well'): 1.5,
    ('Meadow Well', 'North Shields'): 2.3,
    ('North Shields', 'Tynemouth'): 2.8,
    ('Tynemouth', 'Cullercoats'): 3.0,
    ('Cullercoats', 'Whitley Bay'): 1.5,
    ('Whitley Bay', 'Monkseaton'): 2.0,
    ('Monkseaton', 'West Monkseaton'): 2.1,
    ('West Monkseaton', 'Shiremoor'): 2.9,
    ('Shiremoor', 'Northumberland Park'): 2.2,
    ('Northumberland Park', 'Palmersville'): 2.7,
    ('Palmersville', 'Benton'): 2.3,
    ('Benton', 'Four Lane Ends'): 2.0,
    ('Four Lane Ends', 'Longbenton'): 1.7,
    ('Longbenton', 'South Gosforth'): 2.1,
    ('Pelaw', 'Hebburn'): 3.7,
    ('Hebburn', 'Jarrow'): 2.9,
    ('Jarrow', 'Bede'): 2.4,
    ('Bede', 'Simonside'): 2.0,
    ('Simonside', 'Tyne Dock'): 2.0,
    ('Tyne Dock', 'Chichester'): 4.3,
    ('Chichester', 'South Shields'): 3.1,
}
