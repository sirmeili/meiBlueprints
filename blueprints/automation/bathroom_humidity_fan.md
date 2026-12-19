# Bathroom humidity vent fan

Turns a bathroom vent fan on when a shower makes humidity rise fast. Keeps it on until humidity is back near where it started (or has leveled off), alerts you if the fan can't clear the room, and shuts off fans someone switched on by hand, even across a Home Assistant restart.

Blueprint file: [`bathroom_humidity_fan.yaml`](bathroom_humidity_fan.yaml)

## Terms

These words have a specific meaning in this blueprint and this doc.

- **Humidity run**: the fan running because humidity rose fast or passed the hard limit.
- **Manual run**: the fan switched on by a person.
- **Fast rise**: humidity rising faster than the fast-rise rate for 1 minute.
- **Hard limit**: the humidity level that turns the fan on as a backup if a fast rise was missed.
- **Start humidity**: humidity at the moment a humidity run started.
- **Dry target**: the level a humidity run aims to get back to.
- **Leveled off**: humidity has stopped changing (rate between -0.15 and 0.15 %/min).
- **Rate helper**: the Derivative helper that gives the humidity rate in %/min.
- **Manual timer**: the Timer helper that counts down a manual run.

## What it does

- **Turns on** after a fast rise (default 1 %/min for 1 minute, which catches a shower early), or when humidity stays above the hard limit (default 75%) for 2 minutes.
- **Turns off** after the minimum run time (default 10 min) once either:
  - humidity is at or below the dry target and no longer rising (rate below 0.2 %/min). For a humidity run started by a fast rise, the dry target is start humidity + return margin (default 3%); or
  - humidity has leveled off within the leveled-off margin (default 10%) of start humidity. This covers humid days when the whole house is damp. Once humidity stops changing, the fan isn't removing water any more.
  - For a humidity run started by the hard limit, or one that came from a manual run, the dry target is the hard limit minus the leveled-off margin (65% with defaults).
- **Alerts:** if the room isn't clear after "Alert after" (default 60 min), it runs your alert actions. It keeps trying for "Extra run time after alert" (default 60 min), then turns the fan off regardless. `room_humidity` and `start_humidity` can be used in alert templates.
- **Manual runs:** when someone turns the fan on, the manual timer starts for "Manual run time" (default 20 min). When it finishes, if the fan is still on: room not humid → fan off; room humid (a fast rise, or above the hard limit) → it carries on as a humidity run. This replaces simple "turn the fan off after N minutes" automations.
- **Restarts:** the manual timer has Restore on, so the countdown survives a restart. If Home Assistant starts with the fan on and no countdown running (the manual timer ran out while Home Assistant was down, or a humidity run was cut off), it checks right away: not humid → off, humid → humidity run. If Restore is off on the manual timer, the fan just turns off at startup when the room isn't humid.
- Works with a `fan` or a `switch` entity.
- Runs in `single` mode: during a humidity run, other triggers are ignored silently. That is also why the automation turning the fan on doesn't start a manual run.

## Required helpers (one set per bathroom)

**Rate helper: Derivative sensor** (Settings → Devices & services → Helpers → Create helper → Derivative sensor):

| Field | Value |
|---|---|
| Name | e.g. "Bathroom Humidity Rate" |
| Input sensor | the bathroom's humidity sensor |
| Precision | 2 |
| Time window | 00:05:00 (smooths single-reading spikes) |
| Time unit | Minutes (so the value is %/min) |
| Max sub-interval | 00:01:00 |

The max sub-interval matters: many Zigbee humidity sensors (e.g. SONOFF SNZB-02P) only report when the value changes. Without it the rate never decays back to 0, and the leveled-off check can't work.

**Manual timer: Timer** (Create helper → Timer): any name, e.g. "Bathroom Fan Manual". **Turn on "Restore".** The duration set on the timer doesn't matter; the blueprint uses its own "Manual run time". Use a separate manual timer for each fan.

## Hardware per bathroom

- A humidity sensor (`sensor` with `device_class: humidity`, e.g. `sensor.bathroom_humidity`) where the shower's moisture reaches it, but not in the spray.
- A vent fan Home Assistant can switch (a `fan` entity such as `fan.bathroom_vent_fan`, or a `switch` on the fan circuit).

## Setup

1. Create the rate helper (Derivative sensor, e.g. `sensor.bathroom_humidity_rate`) and the manual timer (Timer with Restore on, e.g. `timer.bathroom_fan_manual`).
2. Import the blueprint from its GitHub URL:
   `https://github.com/sirmeili/meiBlueprints/blob/main/blueprints/automation/bathroom_humidity_fan.yaml`
3. Create an automation from it: pick the humidity sensor, rate helper, fan and manual timer. Adjust settings; add alert actions.
4. Disable older automations that switch the same fan, so they don't fight.

## Tuning tips

- Showers not detected → lower the fast-rise rate (try 0.5 %/min). Sensors far from the shower see slower rises.
- Fan stops while the room still feels damp → lower the return margin or the leveled-off margin.
- Fan runs too long on humid days → raise the leveled-off margin.
- Sensors can read several % off. A steady offset barely matters, because the blueprint compares the room to its own start humidity. Correct it with the sensor's calibration setting if needed.

## Example alert action

```yaml
- action: notify.mobile_app_<your_phone>
  data:
    title: Bathroom still humid
    message: >-
      The vent fan has run for an hour and humidity is still {{ room_humidity }}%
      (it started at {{ start_humidity }}%). Check the fan or the door.
```
