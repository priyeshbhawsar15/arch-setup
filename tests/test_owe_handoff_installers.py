"""Wallpaper Controller and Lock Screen Explorer hand the wallpaper to OWE."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / 'config/plugin-sources.json').read_text())


class WallpaperController(unittest.TestCase):
    def test_pinned_to_watched_folders(self):
        self.assertEqual(SOURCES['install-wallpaper-controller.sh']['pin'], '542593450259546e7057b0c1d6d58c82a90c3e4a')

    def test_no_wallpaper_engine_renderer(self):
        for name in ('install-wallpaper-controller.sh', 'hypr/scripts/monitor-mode-toggle.sh'):
            self.assertNotIn('linux-wallpaperengine', (ROOT / name).read_text(), name)

    def test_installs_ffmpeg_for_video_posters(self):
        self.assertIn('install_dependency ffmpeg ffmpeg repo', (ROOT / 'install-wallpaper-controller.sh').read_text())

    def test_seed_has_no_renderer_settings(self):
        seed = json.loads((ROOT / 'omarchy/wallpaper-controller.json').read_text())
        self.assertNotIn('spanGroups', seed)
        self.assertNotIn('renderer', seed)

    def test_seed_watches_video_folder(self):
        seed = json.loads((ROOT / 'omarchy/wallpaper-controller.json').read_text())
        self.assertEqual(seed['folders'], ['~/Videos/wallpapers'])
        self.assertTrue(seed['rotationEnabled'] and seed['wallpaperEnabled'])
        self.assertFalse([item for item in seed['cycle'] if item.startswith('we:')])


class LockExplorer(unittest.TestCase):
    TEXT = (ROOT / 'install-lock-explorer.sh').read_text()

    def test_pinned_to_keep_link_sides(self):
        self.assertEqual(SOURCES['install-lock-explorer.sh']['pin'], '2a72f0e6051760d8dd42f4852e7d5ff5197cea9c')
        self.assertIn('plugin_commit="2a72f0e6051760d8dd42f4852e7d5ff5197cea9c"', self.TEXT)

    def test_ensures_lock_feed_module(self):
        self.assertRegex(self.TEXT, r'pacman -Q owe-lockfeed[^\n]*\|\|[^\n]*omarchy pkg add owe-lockfeed')

    def test_configure_clears_old_lock_video(self):
        script = self.TEXT.split('configure_plugin() {', 1)[1].split("python3 - <<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            shell = Path(tmp) / 'shell.json'
            shell.write_text(json.dumps({'plugins': [{'id': 'io.github.sirjul1337.lock-explorer',
                                                      'video': '/old/lock.mp4', 'design': 'keep'}]}))
            env = dict(os.environ, MANAGED_CONFIG_HELPER=str(ROOT / 'config/managed-config.py'), SHELL_CONFIG=str(shell),
                       PLUGIN_ID='io.github.sirjul1337.lock-explorer',
                       MONITOR_ROLES=json.dumps({'main': 'DP-6', 'side_left': 'DP-5', 'side_right': 'DP-4'}),
                       MONITOR_POLICY=(ROOT / 'monitor-layout.json').read_text())
            subprocess.run(['python3', '-B', '-c', script], env=env, check=True)
            entry = json.loads(shell.read_text())['plugins'][0]
        self.assertNotIn('video', entry)
        self.assertEqual(entry['design'], 'keep')
        self.assertEqual(entry['wallpaperSpanGroups'], [['DP-5', 'DP-4']])
        # The Lenovos drop their link after DPMS off, so they are disabled
        # once every output is dark instead of being kept lit under black.
        self.assertEqual(entry['phasedPower']['disableMonitors'], ['DP-5', 'DP-4'])
        self.assertEqual(entry['phasedPower']['keepLinkMonitors'], [])
        # Disabling needs every output at 100%, so a fresh side tint starts there.
        self.assertEqual(entry['phasedPower']['sideTint'], 100)

    def test_current_check_requires_no_lock_video(self):
        check = self.TEXT.split('managed_config_is_current() {', 1)[1].split('\n}\n', 1)[0]
        self.assertIn('(has("video") | not)', check)
        self.assertIn('.phasedPower.keepLinkMonitors == [$policy.lockKeepLink[]? | $roles[.]]', check)
        self.assertIn('.phasedPower.disableMonitors == [$policy.lockDisable[]? | $roles[.]]', check)


if __name__ == '__main__':
    unittest.main()
