# Bathroom humidity vent fan

Turns a bathroom vent fan on when a shower makes humidity rise fast or pushes the bathroom well above a nearby reference room. Keeps it on until the bathroom is back near the reference room, or has come down from its peak and stopped falling. Alerts you if the fan can't clear the room, and shuts off fans someone switched on by hand, even across a Home Assistant restart.

Blueprint file: [`bathroom_humidity_fan.yaml`](bathroom_humidity_fan.yaml)

## Terms

These words have a specific meaning in this blueprint and this doc.

- **Humidity run**: the fan running because humidity rose fast or passed the hard limit.
- **Manual run**: the fan switched on by a person.
- **Fast rise**: humidity rising faster than the fast-rise rate for 1 minute.
- **Hard limit**: the humidity level that turns the fan on as a backup if a fast rise was missed.
- **Reference sensor**: an optional humidity sensor in a nearby room that showers don't affect (e.g. the bedroom next door). It says what "normal" humidity is right now.
- **Start humidity**: humidity at the moment a humidity run started.
- **Peak humidity**: the highest bathroom humidity seen during the current humidity run.
- **Settled**: humidity is no longer falling faster than the settled rate (default 0.15 %/min) and not rising (below 0.2 %/min). It has to stay that way for "Settled for" (default 3 min) to count, because the rate helper briefly reads close to 0 between sensor updates.
- **Rate helper**: the Derivative helper that gives the humidity rate in %/min.
- **Manual timer**: the Timer helper that counts down a manual run.

## What it does

- **Turns on** when any of these happens:
  - a fast rise (default 1 %/min for 1 minute), which catches a shower early;
  - with a reference sensor, the bathroom stays more than "Above reference to turn on" (default 10%) above the reference room for 2 minutes **and** humidity is rising at least "Rising rate for the reference start" (default 0.3 %/min). The rising check stops humid air drifting in through open windows from starting the fan with no shower;
  - humidity stays above the hard limit (default 80%) for 2 minutes, as a backup.
- **Turns off** after the minimum run time (default 10 min), once humidity isn't rising and either:
  - with a reference sensor, the bathroom is within "Above reference to turn off" (default 5%) of the reference room; or
  - humidity has dropped at least "Drop from peak" (default 5%) below the peak humidity and has stayed settled for "Settled for" (default 3 min). With a reference sensor, the bathroom must also be within "Above reference to turn on" of the reference room for this to count.
- **Why the peak matters:** during a shower the bathroom often levels off around 80–85%. Humidity has stopped changing, but the room isn't dry. Requiring a drop from the peak keeps the fan on through that plateau, and through a second shower right after the first.
- **Why the reference sensor helps:** it gives a real "dry enough" target that follows the weather. On a humid day the whole house may sit at 70%+, and the bathroom can't get back to a fixed number. Without a reference sensor the blueprint still works, using the drop-from-peak rule alone. If the reference sensor goes offline, it falls back to that rule until the sensor is back.
- **Turned off by hand:** if someone switches the fan off during a humidity run, the run ends there (within about 30 seconds) with no alert, and the fan stays off.
- **Reference sensor offline:** the reference sensor is checked again every 30 seconds during a run. If it is offline when a run starts (for example right after a restart), the run uses the drop-from-peak rule until it comes back, then uses the reference again.
- **Shower runs and other runs:** a run counts as a shower run if it was started by a fast rise or the hard limit, or humidity climbs at least "Drop from peak" above where the run started. Other runs (e.g. started by the reference comparison, or a manual run that ended with the room still humid) never alert.
- **Fan isn't helping:** for a run that isn't a shower run, if humidity hasn't dropped at least "Must drop by" (default 2%) after "Give up after" (default 20 min), the fan turns off quietly. This covers humid air coming in from outside, when the vent fan can't do anything.
- **Pausing the reference comparison:** optionally pick entities (e.g. a window fan, a window sensor or an "windows open" toggle). While any of them is on, the reference sensor is ignored for both starting and stopping; showers still turn the fan on through the fast rise and hard limit. Leave it empty for a bathroom whose only way to dry out is its vent fan.
- **Alerts:** for a shower run, the clock starts when the shower ends: humidity first 2% below its peak (a new peak, such as a second shower, restarts it). If the room still isn't clear "Alert after the shower" (default 45 min) later, it runs your alert actions, keeps trying for "Extra run time after alert" (default 60 min), then turns the fan off. A long shower no longer uses up the alert time. `room_humidity`, `start_humidity`, `peak_humidity` and `reference_humidity` can be used in alert templates.
- **Overall limit:** whatever else happens (a stuck sensor, a shower left running), the fan turns off "Never run longer than" (default 180 min) after it turned on, with the alert first if it hasn't been sent.
- **Manual runs:** when someone turns the fan on, the manual timer starts for "Manual run time" (default 20 min). When it finishes, if the fan is still on: room not humid → fan off; room humid (a fast rise, above the reference by the turn-on amount, or above the hard limit) → it carries on as a humidity run.
- **Restarts:** the manual timer has Restore on, so the countdown survives a restart. If Home Assistant starts with the fan on and no countdown running, it checks right away: not humid → off, humid → humidity run.
- Works with a `fan` or a `switch` entity.
- Runs in `single` mode: during a humidity run, other triggers are ignored silently. That is also why the automation turning the fan on doesn't start a manual run.
- Needs Home Assistant 2025.4 or later (the run updates the peak humidity inside a loop).
- `Return margin` and `Leveled-off margin` from earlier versions no longer do anything. They are kept so existing automations still load.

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

- Optional, but recommended: a humidity sensor in a nearby room to use as the reference sensor. It can be shared by several bathrooms.
- Optional: anything that means the reference room isn't comparable right now (a window fan's switch, window sensors), for "Pause the reference comparison while on".
- A humidity sensor (`sensor` with `device_class: humidity`, e.g. `sensor.bathroom_humidity`) where the shower's moisture reaches it, but not in the spray.
- A vent fan Home Assistant can switch (a `fan` entity such as `fan.bathroom_vent_fan`, or a `switch` on the fan circuit).

## Setup

1. Create the rate helper (Derivative sensor, e.g. `sensor.bathroom_humidity_rate`) and the manual timer (Timer with Restore on, e.g. `timer.bathroom_fan_manual`).
2. Import the blueprint from its GitHub URL:
   `https://github.com/sirmeili/meiBlueprints/blob/main/blueprints/automation/bathroom_humidity_fan.yaml`
3. Create an automation from it: pick the humidity sensor, rate helper, fan and manual timer, and the reference sensor if you have one. Adjust settings; add alert actions.
4. Disable older automations that switch the same fan, so they don't fight.

## Tuning tips

- Showers not detected → lower the fast-rise rate (try 0.5 %/min). Sensors far from the shower see slower rises.
- Fan stops while the room still feels damp → lower "Above reference to turn off", or raise "Drop from peak".
- Fan runs long after the room feels dry → raise "Above reference to turn off". Set it a little above the gap the bathroom and reference room normally have (check both sensors' history at a time nobody has showered).
- Fan turns on with no shower on humid days → raise "Rising rate for the reference start", "Above reference to turn on" or the hard limit, or add the window fan / window sensors to "Pause the reference comparison while on".
- Sensors can read several % off. A steady offset between the bathroom and reference sensors is fine: it is what "Above reference to turn off" allows for. Correct a sensor with its calibration setting if needed.

## Example alert action

```yaml
- action: notify.mobile_app_<your_phone>
  data:
    title: Bathroom still humid
    message: >-
      The vent fan has run for an hour and humidity is still {{ room_humidity }}%
      (peak {{ peak_humidity }}%, next room {{ reference_humidity }}%). Check the fan or the door.
```
