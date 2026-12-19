# meiBlueprints

Home Assistant blueprints by sirmeili.

## Layout

| Folder | Blueprint domain |
|---|---|
| `blueprints/automation/` | Automation blueprints |
| `blueprints/script/` | Script blueprints |
| `blueprints/template/` | Template entity blueprints |

## Blueprints

| Name | Description | Doc | YAML |
|---|---|---|---|
| Bathroom humidity vent fan | Runs a bathroom vent fan when a shower makes humidity rise fast, until the room is dry again; also times out manual runs. | [Doc](blueprints/automation/bathroom_humidity_fan.md) | [YAML](blueprints/automation/bathroom_humidity_fan.yaml) |

## Importing

In Home Assistant go to **Settings → Automations & scenes → Blueprints → Import blueprint**
and paste the GitHub URL of the blueprint file, for example:

```
https://github.com/sirmeili/meiBlueprints/blob/main/blueprints/automation/<name>.yaml
```

Each blueprint's `source_url` points at its own file, so **Re-import blueprint** pulls updates.
Keep file paths stable once a blueprint is in use.

## Validating

CI checks every blueprint on pull requests and pushes to `main`. To run the same check locally:

```
pip install pyyaml && python scripts/validate_blueprints.py
```
