# Tyne and Wear Metro for Home Assistant

Live Tyne and Wear Metro arrivals in Home Assistant: minutes until the next
train on each platform of your station, where it's going, and Nexus service
alerts.

No API key or account needed. It reads the public
[Nexus live map](https://metro-rti.nexus.org.uk/MapEmbedded) once a minute.

## What you get

Add a station and you get one device with:

| Entity | State | Attributes |
| --- | --- | --- |
| `sensor.<station>_metro_platform_1` (one per platform) | Minutes until the next train | `destination`, `due` (HH:MM), `estimated`, `towards`, and `trains`: the next few trains, each with `destination`, `minutes`, `due`, `line`, `train`, `stops_away`, `estimated`, `last_seen` |
| `sensor.<station>_metro_service_alerts` | Number of Nexus alerts | `alerts` (the text of each), `mentions_this_station` |

The sensors go unavailable if the live map can't be reached, and come back by
themselves.

You can add as many stations as you like. They share one fetch a minute.

## Install

### HACS

1. In HACS, open the menu (⋮) > **Custom repositories**.
2. Add `https://github.com/owensy/ha-twmetro` as an **Integration**.
3. Install **Tyne and Wear Metro** and restart Home Assistant.

### By hand

Copy `custom_components/twmetro` into your Home Assistant `config/custom_components`
folder and restart.

## Set up

**Settings > Devices & services > Add integration > Tyne and Wear Metro**, then
pick your station. To list more or fewer trains per platform, open the
integration's **Configure** (1 to 10, default 3).

## Examples

A tile for the next train towards South Shields:

```yaml
type: tile
entity: sensor.hebburn_metro_platform_1
name: Next Metro to South Shields
```

The next three trains as a list (Markdown card):

```yaml
type: markdown
content: >
  {% for t in state_attr('sensor.hebburn_metro_platform_2', 'trains') or [] %}
  **{{ t.destination }}** {{ 'due' if t.minutes == 0 else t.minutes ~ ' min' }}{{ ' (est.)' if t.estimated }}
  {% else %}No trains due{% endfor %}
```

A nudge to leave for the station:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.hebburn_metro_platform_2
    below: 9
    above: 6
conditions:
  - condition: time
    after: "07:30:00"
    before: "08:30:00"
    weekday: [mon, tue, wed, thu, fri]
actions:
  - action: notify.mobile_app_your_phone
    data:
      message: >
        Metro to {{ state_attr('sensor.hebburn_metro_platform_2', 'destination') }}
        in {{ states('sensor.hebburn_metro_platform_2') }} minutes.
```

## How the times are worked out

The live map shows where every train was last seen and an ETA for one station
near it. It doesn't give departure boards, so this integration follows each
train along its line, adding the usual time between stations. It learns those
times from the live map as it runs, and assumes trains turn round at the end of
the line and come back.

- Trains one stop away use the live map's own ETA (`estimated: false`).
- Further out the times are estimates (`estimated: true`). Expect them to be a
  minute or two out, more for trains still a long way off or turning round at
  the end of the line.
- At the end of the line (Airport, South Hylton, St James, South Shields) the
  time is when the next train should leave, which depends on how long it waits.

## Limitations

- This uses an unofficial feed. If Nexus changes or closes the live map, the
  sensors go unavailable until the integration is updated. Please open an issue.
- Trains that haven't entered service yet don't appear, so first trains of the
  day and trains joining from the depot show up late.
- Platform numbers follow the usual Metro pattern (1 and 2; 3 and 4 at
  Monument's lower level). A few stations with extra platforms may differ.

Not affiliated with or endorsed by Nexus or the Tyne and Wear Metro.

## Licence

MIT
