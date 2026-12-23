import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "config/managed-config.py"


class MenuEditsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.menu = self.home / "menu.jsonc"
        self.env = {**os.environ, "HOME": str(self.home), "XDG_STATE_HOME": str(self.home / "state")}

    def run_edit(self, command, *args):
        return subprocess.run(["python3", str(SCRIPT), command, str(self.menu), *args],
                              env=self.env, text=True, capture_output=True)

    def test_merge_preserves_comments_and_independent_entries(self):
        self.menu.write_text('{\n // keep this note\n "style.custom": {"action": "printf \\\"hello\\\""},\n}\n')
        self.menu.chmod(0o640)
        payload = json.dumps({"style.hyprland.omaland": {"label": "Editor", "action": "edit \"a\""}})
        result = self.run_edit("merge-menu", payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('// keep this note', self.menu.read_text())
        self.assertIn('"style.custom": {"action": "printf \\\"hello\\\""}', self.menu.read_text())
        self.assertEqual(stat.S_IMODE(self.menu.stat().st_mode), 0o640)
        self.assertEqual(self.run_edit("check-menu", payload).returncode, 0)
        before = self.menu.stat().st_mtime_ns
        self.assertEqual(self.run_edit("merge-menu", payload).returncode, 0)
        self.assertEqual(self.menu.stat().st_mtime_ns, before)
        backups = list((self.home / "state/arch-setups/backups").glob("menu-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(stat.S_IMODE(backups[0].stat().st_mode), 0o700)

    def test_remove_exact_key_preserves_shared_parent_and_sibling(self):
        self.menu.write_text('{\n "style.hyprland": {"label":"My own parent"},\n "style.hyprland.omaland": {"label":"Editor"},\n "style.hyprland.custom": {"label":"Mine"}\n}\n')
        result = self.run_edit("remove-menu", "style.hyprland.omaland", "--empty-parent", "style.hyprland")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.menu.read_text()), {
            "style.hyprland": {"label": "My own parent"},
            "style.hyprland.custom": {"label": "Mine"}})

    def test_remove_multiple_keys_and_empty_parent_leaves_valid_menu(self):
        self.menu.write_text('{"style.custom":{},"style.hyprland":{},"style.hyprland.omaland":{},"style.hyprland.edit":{}}')
        result = self.run_edit("remove-menu", "style.hyprland.omaland", "style.hyprland.edit", "--empty-parent", "style.hyprland")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.menu.read_text()), {"style.custom": {}})

    def test_remove_keeps_comments_between_entry_and_its_comma(self):
        # Shibumi writes its routing marker after the previous entry and puts
        # the separating comma on its own line; removing that entry must not
        # take the marker with it (it did on 2026-12-08).
        self.menu.write_text(
            '{\n'
            '  "style.lock-explorer": {"label": "Lock"},\n'
            '  "style.hyprland": {"label": "Hyprland"},\n'
            '  "style.hyprland.omaland": {"label": "Editor"},\n'
            '  "style.hyprland.edit": {"label": "Edit"}\n'
            '  // shibumi-picker-routing-start\n'
            '  ,\n'
            '  "style.theme": {"label": "Theme"}\n'
            '  // shibumi-picker-routing-end\n'
            '}\n')
        result = self.run_edit("remove-menu", "style.hyprland.omaland", "style.hyprland.edit",
                               "--empty-parent", "style.hyprland")
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.menu.read_text()
        self.assertIn('// shibumi-picker-routing-start', text)
        self.assertIn('// shibumi-picker-routing-end', text)
        self.assertLess(text.index('routing-start'), text.index('"style.theme"'))
        self.assertLess(text.index('"style.lock-explorer"'), text.index('routing-start'))
        self.assertEqual(self.run_edit("check-menu", '{}').returncode, 0)
        self.assertEqual(sorted(k for k in json.loads(
            '\n'.join(l for l in text.splitlines() if not l.strip().startswith('//')))),
            ["style.lock-explorer", "style.theme"])

    def test_merge_keeps_menu_valid_without_the_shibumi_block(self):
        # Shibumi cuts its whole marked block out before it parses the menu.
        # An entry added below the block needs the comma inside it, which made
        # every later Shibumi update fail (it did on 2026-12-24).
        block = ('  // shibumi-picker-routing-start\n{lead}'
                 '  "appearance.theme": {{"label": "Theme"}}\n'
                 '  // shibumi-picker-routing-end\n')
        for name, before, lead in (
                ('separator inside the block', '  "style.custom": {"label": "Mine"}\n', '  ,\n'),
                ('comma before the block', '  "style.custom": {"label": "Mine"},\n', ''),
                ('nothing before the block', '', '')):
            with self.subTest(name):
                self.menu.write_text('{\n' + before + block.format(lead=lead) + '}\n')
                for key in ('system.windows', 'system.other'):
                    result = self.run_edit('merge-menu', json.dumps({key: {'label': key}}))
                    self.assertEqual(result.returncode, 0, result.stderr)
                text = self.menu.read_text()
                self.assertIn('"appearance.theme"', text)
                start = text.index('  // shibumi-picker-routing-start')
                marker = '// shibumi-picker-routing-end\n'
                self.menu.write_text(text[:start] + text[text.index(marker) + len(marker):])
                result = self.run_edit('check-menu', json.dumps(
                    {key: {'label': key} for key in ('system.windows', 'system.other')}))
                self.assertEqual(result.returncode, 0, result.stderr + self.menu.read_text())

    def test_invalid_input_never_overwrites_original(self):
        original = '{"custom": {broken}\n}'
        self.menu.write_text(original)
        result = self.run_edit("merge-menu", '{"owned":{}}')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.menu.read_text(), original)

    def test_keep_existing_parent_does_not_replace_user_configuration(self):
        self.menu.write_text('{"style.hyprland":{"label":"My label"}}')
        result = self.run_edit("merge-menu", '{"style.hyprland":{"label":"Default"},"style.hyprland.omaland":{}}',
                               "--keep-existing", "style.hyprland")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.menu.read_text())["style.hyprland"], {"label":"My label"})


if __name__ == "__main__":
    unittest.main()
