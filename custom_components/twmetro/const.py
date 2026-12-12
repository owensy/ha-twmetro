"""Constants for the Tyne and Wear Metro integration."""

from datetime import timedelta

DOMAIN = "twmetro"
VERSION = "1.0.0"

CONF_STATION = "station"
CONF_MAX_TRAINS = "max_trains"
DEFAULT_MAX_TRAINS = 3

FEED_BASE = "https://metro-rti.nexus.org.uk/api/geo"
TRAINS_URL = f"{FEED_BASE}/traindirections.kml"
ALERTS_URL = f"{FEED_BASE}/alerts.kml"
USER_AGENT = f"ha-twmetro/{VERSION} (Home Assistant integration; +https://github.com/owensy/ha-twmetro)"

# One fetch a minute, shared by every station you add.
UPDATE_INTERVAL = timedelta(seconds=60)
