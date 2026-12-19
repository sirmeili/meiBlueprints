import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_blueprints import validate_repo  # noqa: E402

BASE = "https://github.com/sirmeili/meiBlueprints/blob/main/"


def blueprint(rel_path, domain="automation", source_url=None, min_version='"2024.10.0"',
              inputs=None, body=None):
    source_url = source_url if source_url is not None else BASE + rel_path
    inputs = inputs if inputs is not None else textwrap.dedent("""\
        target_light:
          name: Light
          selector:
            entity:
              domain: light
        brightness:
          name: Brightness
          default: 50
          selector:
            number:
              min: 0
              max: 100
        """)
    body = body if body is not None else textwrap.dedent("""\
        actions:
          - action: light.turn_on
            target:
              entity_id: !input target_light
            data:
              brightness_pct: !input brightness
        """)
    min_line = f"  homeassistant:\n    min_version: {min_version}\n" if min_version else ""
    return (
        "blueprint:\n"
        "  name: Test\n"
        f"  domain: {domain}\n"
        f"  source_url: {source_url}\n"
        f"{min_line}"
        "  input:\n"
        + textwrap.indent(inputs, "    ")
        + body
    )


class ValidateRepoTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for folder in ("automation", "script", "template"):
            (self.root / "blueprints" / folder).mkdir(parents=True)
            (self.root / "blueprints" / folder / ".gitkeep").touch()

    def tearDown(self):
        self._tmp.cleanup()

    def add(self, rel_path, text, doc=True):
        path = self.root / rel_path
        path.write_text(text, encoding="utf-8")
        if doc:
            path.with_suffix(".md").write_text("# Doc\n", encoding="utf-8")

    def test_empty_folders_pass(self):
        self.assertEqual(validate_repo(self.root), [])

    def test_valid_blueprint_passes(self):
        rel = "blueprints/automation/good.yaml"
        self.add(rel, blueprint(rel))
        self.assertEqual(validate_repo(self.root), [])

    def test_unparseable_yaml_is_reported(self):
        rel = "blueprints/automation/broken.yaml"
        self.add(rel, "blueprint:\n  name: [unclosed\n")
        problems = validate_repo(self.root)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith(rel + ": YAML does not parse"), problems[0])

    def test_domain_must_match_folder(self):
        rel = "blueprints/script/wrong_domain.yaml"
        self.add(rel, blueprint(rel, domain="automation"))
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: blueprint.domain is 'automation' but the folder expects 'script'"],
        )

    def test_blueprint_outside_known_folders_is_reported(self):
        rel = "blueprints/misc/stray.yaml"
        (self.root / "blueprints" / "misc").mkdir()
        self.add(rel, blueprint(rel, domain="misc"))
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: must be in blueprints/automation, blueprints/script or blueprints/template"],
        )

    def test_source_url_must_point_at_own_file_on_main(self):
        rel = "blueprints/automation/moved.yaml"
        self.add(rel, blueprint(rel, source_url=BASE + "blueprints/automation/old_name.yaml"))
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: blueprint.source_url must be {BASE}{rel}"],
        )

    def test_min_version_is_required(self):
        rel = "blueprints/automation/no_version.yaml"
        self.add(rel, blueprint(rel, min_version=None))
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: blueprint.homeassistant.min_version is missing"],
        )

    def test_input_reference_must_be_declared(self):
        rel = "blueprints/automation/typo.yaml"
        body = textwrap.dedent("""\
            actions:
              - action: light.turn_on
                target:
                  entity_id: !input target_lihgt
                data:
                  brightness_pct: !input brightness
            """)
        self.add(rel, blueprint(rel, body=body))
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: !input target_lihgt is not a declared input"],
        )

    def test_inputs_in_sections_and_anchors_are_accepted(self):
        rel = "blueprints/automation/sections.yaml"
        inputs = textwrap.dedent("""\
            devices:
              name: Devices
              collapsed: true
              input:
                target_light:
                  name: Light
                  selector:
                    entity:
                      domain: light
            brightness:
              name: Brightness
              default: 50
              selector:
                number:
                  min: 0
                  max: 100
            """)
        body = textwrap.dedent("""\
            actions:
              - wait_template: &ready "{{ true }}"
              - action: light.turn_on
                target:
                  entity_id: !input target_light
                data:
                  brightness_pct: !input brightness
              - wait_template: *ready
            """)
        self.add(rel, blueprint(rel, inputs=inputs, body=body))
        self.assertEqual(validate_repo(self.root), [])

    def test_non_entity_input_needs_default(self):
        rel = "blueprints/automation/no_default.yaml"
        inputs = textwrap.dedent("""\
            target_light:
              name: Light
              selector:
                entity:
                  domain: light
            brightness:
              name: Brightness
              selector:
                number:
                  min: 0
                  max: 100
            """)
        self.add(rel, blueprint(rel, inputs=inputs))
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: input brightness has no default"],
        )

    def test_doc_must_sit_next_to_yaml(self):
        rel = "blueprints/automation/undocumented.yaml"
        self.add(rel, blueprint(rel), doc=False)
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: missing doc blueprints/automation/undocumented.md"],
        )

    def test_file_without_blueprint_block_is_reported(self):
        rel = "blueprints/automation/empty.yaml"
        self.add(rel, "")
        self.assertEqual(
            validate_repo(self.root),
            [f"{rel}: no blueprint: block at the top level"],
        )

    def run_cli(self):
        script = Path(__file__).parent / "validate_blueprints.py"
        return subprocess.run(
            [sys.executable, str(script), str(self.root)],
            capture_output=True, text=True,
        )

    def test_cli_exits_zero_when_valid(self):
        rel = "blueprints/automation/good.yaml"
        self.add(rel, blueprint(rel))
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_cli_prints_problems_and_exits_non_zero(self):
        rel = "blueprints/automation/undocumented.yaml"
        self.add(rel, blueprint(rel), doc=False)
        result = self.run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            result.stdout,
            f"{rel}: missing doc blueprints/automation/undocumented.md\n",
        )


if __name__ == "__main__":
    unittest.main()
