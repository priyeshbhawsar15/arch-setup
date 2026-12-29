# Plugins

## Selection, portable inputs and readiness

No custom plugins are selected by the safe `features.json` default. Use `--profile personal` or a custom feature selection. Direct successful install/disable/remove commands remember choices, and `install-all.sh` honors them; skipping a feature does not itself disable an already-running installation. `--ignore-local-choices` uses only the selected profile. All lifecycle controls below operate independently; do not use a branch-tip plugin updater on these pinned sources.

`--host FILE` selects display identities **and modes/scale/orientation/HDR/workspaces**. `profiles/laptop.json` supports one primary display, empty span/side groups and widget targeting on that output. The assignments below describe the existing `monitor-layout.json` desktop preset, not requirements for every host. Descriptions, connectors or a single primary selector are supported; ambiguous identities fail. Credentials/vault paths/server settings come from local `--settings FILE`, including private token-file references, not hardcoded personal values. See `profiles/settings.example.json` and `SCRIPTS.md`.

`doctor.sh --acceptance` distinguishes missing/invalid deployments (exit 1), pending external prerequisites (exit 2), and local setup checks passing (exit 0). Local configuration is not proof of remote API connectivity or physical screen behavior. Fresh Wallpaper Controller state is stopped/empty; no Workshop collection or missing personal photo is assumed. Source/pin locks are also recorded in `config/plugin-sources.json` and checked against installers in CI.

On a fresh ISO, the entrypoint may request an initial platform-package preparation before plugin installers: Omarchy snapshot/keyring/full system-package upgrade/migrations/hooks, with its update lock where available. Explicit automation approval is `--approve-system-update`; there is no automatic reboot or source-pin advancement. Exit 3 requests reboot/login and a rerun. This keeps built-in plugins package-managed and does not select/enable custom plugins that the feature profile omits. See `SCRIPTS.md` for recovery state and standalone prerequisites.

The [safe application profile's real VM acceptance](docs/reviews/vm-acceptance.md) did not install or certify custom plugins. Their live lifecycle, hardware and authenticated-integration boundaries below remain in force.

## Current monitor assignments

`monitor-layout.json` is the source of display identities and feature assignments. `main` matches the Microstep OLED, `side_left` matches the Lenovo ending in `0x01010101`, and `side_right` matches the Lenovo ending in `0x59333830`. Since the 2026-12-28 cable swap these resolve to DP-4, DP-6 and DP-5 respectively; connector names are discovered, not monitor identities. After moving cables, rerun `./install-monitor-layout.sh`: it rewrites each widget's `targetScreen` and the Lock Explorer outputs. Connector names in older notes and verification records below predate the swap. `lockDisable` names the roles whose monitors drop their link after DPMS off (both Lenovos); once every output is dark the lock disables them as outputs, so they switch off properly instead of reconnecting. The optional `lockKeepLink` would instead keep a role powered under black; a role cannot be in both.

The two Lenovos run at `1920x1080@74.97`, their own reduced-blanking EDID timing, not `1920x1080@60`, so that they get full-range colour. They are HDMI monitors on DP→HDMI adapters. For an HDMI sink, the amdgpu driver (kernel 7.3) leaves `Broadcast RGB` at `Automatic`, which sends limited-range RGB (16–235) for any mode whose timing matches a CEA TV format. 1080p60 is CEA VIC 16. These monitors show limited range as full range, so black looks grey and the picture looks washed out. Hyprland/aquamarine doesn't set `Broadcast RGB`, and the 74.97 Hz timing has no VIC, so the driver sends full-range sRGB instead. To check, read `/sys/kernel/debug/dri/<amdgpu>/crtc-N/amdgpu_current_colorspace` as root: it reads `sRGB` at full range and fails with "No such device" at limited range. The Sunshine landscape layout reuses these modes. A hyprmoncfg profile saved earlier with `@60` overrides this policy and brings the washed-out look back, so save its side displays at 74.97 Hz too.

Every monitor shows the same Shibumi bar: there is no main bar display, and both the monitor policy and the Shibumi installer clear `presentation.mainMonitorDescription`, which turns off the fork's side-monitor filtering. `widgetTargets` assigns Tasks to `side_left` and Quota, Metrics, Weather, Immich and Home Assistant to `side_right`. `wallpaperSpan` selects the portrait pair for Wallpaper Controller and Lock Explorer; `lockMain` and `lockSides` select their power groups. `windowSpan` selects the two displays used by `Super+Ctrl+Shift+F`, and `singleMonitorKeep`/`singleMonitorDisable` configure `Super+Shift+M`. The shortcuts resolve identities each time; Hyprland monitor/workspace rules use descriptions instead of ports.

After changing cables or these assignments, run `./install-monitor-layout.sh` in the active desktop session with the displays connected. It discovers connector names for plugins that require them, preserves unrelated settings, credentials, wallpaper choices, stop state and lock timeout/tint edits, and backs up changes. Missing displays leave existing plugin targets intact; reconnect them and rerun. This setup does not continuously rewrite plugin configuration on hotplug. `./install-all.sh` applies the same policy after feature installation. Change identities/assignments here rather than editing generated files under `~/.config/`; inspect identities with `hyprctl -j monitors all`. For new hardware, update the exact description including serial; ambiguous matches fail instead of selecting another screen.

No feature is enabled by this policy; each plugin keeps its own enable/disable/removal controls below. System Metrics now supports a configuration file in its published source. Changing display policy does not itself advance plugin pins. Monitor geometry remains configurable in hyprmoncfg; its generated profile rules load after the repository's description-based fallback in `hypr/monitors.lua`. A window span requires horizontally adjacent displays with matching logical heights. The monitor manager can override single-monitor rules when applying a profile; reapply the toggle after such a layout change.

## Main-screen Bluetooth bar control

Shibumi's existing `hancore.shibumi.bluetooth` widget is enabled through its supported G15 setting in `shell.json` (`hancore.shibumi.state` → `shibumi.widgets.G15.enabled: true`). It provides the Bluetooth bar control on every monitor's bar. No new plugin or shortcut is added. Depends on Shibumi and BlueZ. `install-shibumi-shell.sh` seeds this setting when absent, backing up changed configuration. To disable it, turn off Bluetooth's bar slot in Shibumi's layout settings; rerunning the installer now preserves that explicit visibility choice.

## Desktop widget screen lifecycle

System Metrics, Weather, Immich Photo Frame, Obsidian Tasks, and AI Quota now own their window instances through Quickshell `Variants`, keyed by the selected screen object. The published pins below include this source fix. The recorded display-sleep cycle removed and re-added DP-4/DP-6; Hyprland sends layer-shell `closed` on output removal, so the previous singleton windows remained closed even after their screen bindings changed. Screen-owned instances destroy the closed window and create a new one on the appropriate live output. The configured target and existing second-screen/first-screen fallback are preserved; zero screens produces no window. Pin, auto-hide, and data stay in the service/state rather than being reset on hotplug. No polling or forced shell restart is used. DP-4 and DP-6 disable/restore tests passed with the same shell PID; physical sleep/wake remains an interactive follow-up. Each plugin repository includes `HOTPLUG-TEST.md` with lifecycle regression steps. Normal enable/disable controls below remain unchanged.

## Glass desktop widgets

All six desktop widgets (AI Quota, Weather, System, Immich Photo Frame, Home Assistant, Obsidian Tasks) share one look, after the Omalauncher widget kit kept as reference in `docs/omalauncher-widget-kit/` but made transparent. Each plugin carries an identical `Glass.qml` token file, so every colour follows the live Aether palette:

- **Surface:** the card is the Aether background at 58% alpha with a 1px foreground hairline at 12% and 24px corners; inner panels are foreground at 6% with 16px corners. The desktop shows through blurred.
- **Type:** body text about 1.2× the bar's size, titles 1.45×, hero numbers 2.6×. Secondary text is foreground at 72%, so captions stay readable over bright wallpapers. All text is plain text, never markup.
- **Header:** every card starts the same way: a 34px accent badge, a bold title, a one-line status, then the card's own actions, Auto-Hide and Pin as 30px round buttons with tooltips.
- **State colour:** the accent for normal readings; Omarchy's warning colour from 90% usage, 90°C, or 10% quota left; the urgent colour when a quota is exhausted.
- **Motion:** the 320ms edge slide and handle fade run through `Style.duration`, so `omarchy toggle animations` turns them off. Home Assistant reveals instantly by request.

- **Staying clickable:** while a video wallpaper plays, Omarchy's background plugin maps a transparent full-screen `omarchy-background` window on the bottom layer to catch desktop double-clicks. Hyprland stacks surfaces within a layer in the order they map, so a catcher mapped after the widgets (for example when OWE suspends the shell's background) covered them and swallowed every click. Each widget carries `StayClickable.qml`: on Hyprland's `openlayer>>omarchy-background` event it waits 150ms, moves its window to the background layer for 80ms and back, which re-adds it on top of the bottom layer. Pinned widgets live on the overlay layer and are unaffected. (Hyprland's layer-rule `order` only orders exclusive-zone reservation, not stacking, so a rule cannot fix this.)

The Immich frame keeps its tilted Polaroid paper as a deliberate art object; only its controls, edge strip and placement follow the system.

The blur is a Hyprland layer rule, not part of the plugin. Each widget's installer writes one Quattro toggle file, `~/.local/state/omarchy/toggles/hypr/widget-glass-<widget>.lua`, holding `hl.layer_rule({ match = { namespace = "^<layer namespace>$" }, blur = true, ignore_alpha = 0.2 })` for that widget's layer, and reloads Hyprland only when the file changes. `--disable` and `--remove` delete the file again. It relies on decoration blur being enabled, which Omarchy's defaults do. Without the rule the widgets still work; they are simply see-through without frosting.

## Side-monitor widget grid

The `side_right` display (the right-hand portrait, 1080×1920) holds two columns of 390px cards, flush with its edges behind a 16px gutter, with exact 16px gaps between cards. The left column holds things to glance at, the right column things to act on. Each plugin sets its own top in plain pixels, so the grid does not drift with Omarchy's spacing scale:

| Column | Widget | Top (y) | Notes |
| --- | --- | --- | --- |
| Left | Immich Photo Frame | 45 | Window top; the tape meets y 56 and the paper is centred on the card column |
| Left | Weather | 562 | Below the frame's shadow; 163px tall |
| Left | System | 741 | 16px below Weather |
| Right | AI Quota | 56 | `topMargin` in `omniroute-quota.json`; about 631px tall with four providers |
| Right | Home Assistant | 703 | 16px below AI Quota; a numeric `topMargin` overrides |

Both columns start at y 56, just under the bar. Left-column widgets auto-hide into the left edge and right-column ones into the right. A card whose height changes must move the cards below it in their own repositories. Obsidian Tasks has `side_left` (the left portrait display) to itself, anchored bottom-left behind the same 16px gutter.

## OWE span groups (`owe-span`)

- **Type:** Customized community component: Omarchy's wallpaper engine (OWE), a system package rather than a shell plugin, maintained in a fork.
- **Original upstream URL:** `https://github.com/omacom/owe`
- **Installation source:** `https://github.com/priyeshbhawsar15/owe.git`, branch `priyesh/integration`
- **Pinned commit:** `51b1f535bf6414d667c19475a6055111c33454fb` (upstream `bb7cf42` + `feature/span-groups` + `feature/audio-option`). `f5350fb` on `feature/span-groups` suspends a restarted shell's background again: desk acceptance showed a shell restart (the Lock Explorer installer restarts it) leaving the shell's per-monitor crop of a still above the spanned picture. `cd8b0ef` narrows that to the shell's Background-level layer: the shell's click layer and startup cover share the `omarchy-background` namespace, and acting on them made `owed` block for about a second per extra `omarchy-shell` call on every shell start and suspension.
- **Modifications:** Two branches kept separate so each can be offered upstream on its own. `feature/span-groups` adds `[span] groups` to `~/.config/owe/config.toml`: each group's monitors show one picture cropped to cover the group's bounding box in Hyprland's layout. The daemon sends each monitor its slice; the renderer decodes a video once into a canvas for the group and each monitor samples its part; stills are drawn by the renderer (not the shell) while a group is active. `feature/audio-option` adds `[render] audio = false`, which keeps wallpapers silent (`aid=no`) and lets files with sound loop seamlessly. Package-only additions in this repository: `packaging/owe-span/` (PKGBUILD plus the stock package's restart hook, retargeted at `owe-span`).

### Behavior

- The desk's two portrait side monitors (`wallpaperSpan` roles in `monitor-layout.json`) show one wallpaper between them; the main monitor shows its own whole wallpaper. Videos and stills both span.
- Monitors are named in OWE's config by their full description, so the group survives connector changes. A group needs two of its monitors on; with one off, the other shows the whole picture.
- Lock Screen Explorer shows OWE's lock feed for a video background, spanned the same way (see Lock Screen Explorer).
- Wallpaper Controller picks wallpapers and hands them to OWE through `omarchy-theme-bg-set`.

### Dependencies, conflicts, and lifecycle

- `owe-span` `provides=owe` and `conflicts=owe`: it replaces Omarchy's stock `owe` package. Nothing depends on `owe` by name, and `pacman -Syu` does not reinstall stock `owe` over it. The stock `owe-lockfeed` QML module is unchanged and stays package-managed.
- **Install or re-enable:** `./install-owe-span.sh` — builds the pinned fork with `makepkg` (running OWE's test suite), swaps it in with `pacman -U --ask 4`, restarts `owed`, and writes the managed keys (`[span] groups`, `[render] audio = false`, each after a `# Managed by arch-setups/install-owe-span.sh` marker) into `~/.config/owe/config.toml`, leaving other keys and comments alone. Reruns print `already installed` when the package version and managed keys are current.
- **Disable:** `./install-owe-span.sh --disable` — removes only the managed keys, reinstalls stock `owe` (`pacman -S --ask 4 owe`) and restarts `owed`. Spanning stops; everything else keeps working.
- **Remove:** `./install-owe-span.sh --remove` — as disable, after backing up `config.toml` under `~/.local/state/arch-setups/backups/owe-span-remove-<timestamp>/`.
- **Update:** fetch upstream into the fork, rebase or merge the two feature branches, rebuild `priyesh/integration`, run `meson test`, push, then update `_commit`/`pkgver` in `packaging/owe-span/PKGBUILD`, `pin` in `install-owe-span.sh`, `config/plugin-sources.json` and this section together. Once upstream carries a feature, drop that branch from the integration.
- The doctor checks that `owe-span` is installed at the PKGBUILD version and that the managed keys match the host profile.

## Wallpaper Controller

- **Plugin ID:** `priyesh.wallpaper-controller`
- **Type:** Original plugin, maintained in its own repository.
- **Original upstream URL:** Not applicable; this is the original plugin repository.
- **Installation source:** `https://github.com/priyeshbhawsar15/omawallpaper-manager.git`
- **Pinned commit:** `542593450259546e7057b0c1d6d58c82a90c3e4a`
- **Watched folders (2026-12-15):** `5425934` replaces Steam Wallpaper Engine projects with watched folders. Every playable video and image under a watched folder is in the shuffle rotation unless its marker is switched off (`excluded` in the config); a file added later joins on the plugin's next scan (startup, every minute, and when the picker opens). `ffprobe` screens out files with no picture (four of the current `.mp4`s are saved S3 "Access Denied" pages), and poster frames are cached by path, size and modification time. Files added one by one (**Add files**) still join only when switched on. The Workshop listing, the `migrate-legacy` command and the old `linux-wallpaperengine` PID clean-up are gone; `we:` ids and the `renderer`/`spanGroups`/`migratedLegacy` keys are dropped from the config on its next save, and a saved Workshop choice is replaced by a pick from the rotation.
- **OWE hand-off (2026-12-09):** `d32b35b` stops launching `linux-wallpaperengine` and hands every choice to Omarchy's own engine (OWE) through `omarchy-theme-bg-set`, so videos, stills, the side-monitor span (`owe-span`, see above) and the lock screen all follow Omarchy's background. It removes the renderer, frame cropping, wake recovery, black surfaces and lock-video rotation along with the `lock-*` and `recover` commands. Stop sets an opaque black background instead. Restore does nothing when the background link already points at the saved wallpaper, so playback never restarts needlessly. The first apply after upgrading clears a lock video an older version set (`omarchy-shell lock clearVideo`).
- **Wallpaper first (2026-12-09):** `73f9f92` sets the background before Aether retints the theme, so a switch shows the new wallpaper in about half a second instead of after Aether's three to four seconds. Aether runs with the plugin's `bin/aether-shims/omarchy-shell` first on its PATH, which drops Aether's own `shell switchBackground` call (its 160–192 px preview image used to flash on screen) and passes every other shell call through. Aether has no option to leave the background alone, and `OMARCHY_THEME_SKIP_BACKGROUND` only reaches `omarchy-theme-set`, not Aether's own switch.
- **Earlier modifications (history):** `418884c` and before drove `linux-wallpaperengine` directly, with per-scene compatibility lists, a black fallback and wake recovery, monitor-topology relaunches and a separate 30-minute lock-video rotation pool. Those paths are gone. `linux-wallpaperengine-git`, the Steam Wallpaper Engine app (431960) and its Workshop downloads were removed from the desk on 2026-12-15; nothing in this repository installs them.

### Behavior

**Gaming Mode integration (companion service, not another shell plugin):** `install-gaming-mode.sh` installs a separately disableable systemd user service that detects running Steam/Lutris games automatically (including newly installed games), stops Wallpaper Controller through its supported CLI, and re-applies the saved selection after the last detected game exits only if that selection remains disabled/unchanged. Steam Big Picture alone is no longer a trigger; existing wrappers and per-game hooks are not changed. The service also temporarily unloads enabled System Metrics (`priyesh.system-metrics`), Weather (`priyesh.weather-widget`) and Immich (`priyesh.immich-photo-frame`) using supported plugin controls, stopping their QML services/timers and removing surfaces without freezing Quickshell. It journals and restores only those originally enabled; pin/autohide/configuration files remain intact. Missing/already-disabled widgets are left alone; manual plugin lifecycle changes should be made outside an active mode. Bar, notifications, lock/idle and Home Assistant remain enabled. `pausePlugins: []` opts out; see the [controlled experiment](docs/reports/quickshell-selective-pause-20261025-123909.md) for modest memory savings and the absence of a meaningful graphics improvement. This supported unload requires no plugin forks, source edits or pin changes. Already stopped wallpapers remain stopped; automatic rotation is blocked by the controller's persistent stop state. Re-applying resumes from launch, not the video's exact paused timestamp, and may refresh the wallpaper theme. No Wallpaper Controller source changes or pin updates are needed. See [Gaming Mode](gaming/README.md) for VRR, Gamescope and controller setup. Disabling Wallpaper Controller while Gaming Mode is active is unsupported: disable Gaming Mode first. The optional [Steam-first library integration](steam/STEAM-LIBRARY.md) is also a companion script, not a shell plugin: non-Steam games keep Steam library shortcuts (Lutris remains the configuration backend) but appear in the Omarchy launcher as a single direct Lutris entry each, native Steam games keep a Steam entry, and the Lutris application itself remains visible. It also disables Steam Input for the exported Lutris shortcuts (`disableSteamInputForLutris` in the launcher policy) so controllers work in those games; the Home/Guide button behavior is not changed. It does not add another Gamescope layer or modify plugin pins; it removes the managed Steam launchers for non-Steam games, preserves unrelated Omarchy menu settings, and keeps one standard AoE entry instead of account-specific duplicates through its tracked launcher policy. Its tracked metadata policy restores Sims 4/KS visual defaults and excludes the uninstalled HS2 from Steam and the launcher, without deleting prefixes or changing any shell plugin source.

Wallpaper Controller rotates the videos in `~/Videos/wallpapers` (and any other watched folder) through an Omarchy overlay and a Style-menu entry. The seed watches `~/Videos/wallpapers` with rotation on; the installer creates the folder and registers it in an existing config too. Drop a video into the folder and it joins the rotation within a minute, with no other step; delete one and it leaves. The videos themselves are personal data, not tracked here: copy them into the folder on a new machine. Existing personal selections and stop/rotation state remain preserved.

- Rotation interval defaults to 30 minutes when explicitly enabled.
- Videos (`mp4`, `webm`, `m4v`, `mkv`, `mov`) and images in watched folders and their subfolders are listed and rotate unless switched off in the picker; hidden files and files `ffprobe` finds no picture in (broken or half-copied downloads) are skipped. **Add folder** watches another folder; `wallpaper-controller remove-folder DIR` stops watching one. **Add files** adds single files from anywhere, which rotate only when switched on.
- `wallpaper-controller scan` probes new files and makes poster frames (the first scan of the current ~120 videos takes about a minute; after that only new or changed files cost anything). It runs beside the other commands, so it never holds up applying or rotating.
- Applying, rotating, or restoring the active wallpaper sets it as Omarchy's background first, so it shows at once, then runs Aether on the wallpaper's poster to retint the theme without touching the background. OWE draws it: whole on DP-6, spanned across DP-5 and DP-4 by `owe-span`'s `[span] groups`. Lock Screen Explorer shows the same wallpaper (the live video through OWE's lock feed), so the lock and unlocked desktop always match.
- Stopping records a disabled state and sets an opaque black background: automatic rotation checks and session restore leave it off until a wallpaper is explicitly applied or manually cycled again.

The portable seed is `omarchy/wallpaper-controller.json` (watches `~/Videos/wallpapers`, rotation on, nothing else selected). It is copied to `~/.config/omarchy/wallpaper-controller.json` only when absent, then becomes user/plugin-owned state. Updates stage and validate the replacement before stopping the working plugin; hook/activation failure restores the previous checkout, config and enabled state. Dirty/foreign checkouts are refused. Menu removal uses structural JSONC editing and preserves multiline entries/comments/siblings.

### Dependencies and shortcuts

The installer uses Omarchy to install missing `aether`, `imagemagick`, `zenity`, and `ffmpeg` (poster frames for videos). It needs OWE, which `install-owe-span.sh` provides as `owe-span` and runs earlier in `install-all.sh`. `ffprobe` (part of `ffmpeg`) checks that each watched file is playable.

- `Super+Alt+W` opens Wallpaper Controller.
- `Super+Shift+R` advances to the next wallpaper in the rotation. If wallpapers were stopped, this explicit action re-enables them and starts the selected wallpaper.
- `Super+Alt+Q` stops the wallpaper persistently (black background); it remains off across automatic rotation checks and shell/session restoration until a wallpaper is explicitly selected or manually cycled.
- The plugin also adds **Style → Wallpaper Controller** to the Omarchy menu.

### Install, disable, remove, and update

- **Install or re-enable:** `./install-wallpaper-controller.sh` — installs the exact pinned commit, seeds missing configuration, creates and watches `~/Videos/wallpapers`, enables the plugin, restores the active wallpaper and matching Aether theme only when wallpapers are enabled in its saved state, and re-enables its shortcuts. Reruns print `already installed` when the pin, enabled state and watched folder are current. After replacing the checkout it runs `omarchy restart shell`: the plugin's service is `keepLoaded`, so disable/enable and plugin reloads keep running its old QML (and its old timers) until the shell restarts.
- **Disable:** `./install-wallpaper-controller.sh --disable` — disables the Omarchy plugin, stops its helper, removes its menu entry, and writes a Quattro toggle that unbinds all three plugin shortcuts. Do not use `omarchy plugin disable` alone, because it does not clean the helper, menu entry, or Hyprland shortcuts.
- **Remove:** `./install-wallpaper-controller.sh --remove` — privately archives the original checkout/configuration/state before disable hooks, then disables/removes the clean owned plugin and generated background data. Backups are under `~/.local/state/arch-setups/backups/wallpaper-controller-remove-<timestamp>/`.
- **Update:** Do not run `omarchy plugin update priyesh.wallpaper-controller`; it would move to an unpinned branch tip. Request plugin maintenance instead: review and test a candidate commit in the original repository, then update `plugin_commit` in `install-wallpaper-controller.sh` and this document together.

## Shibumi Shell

- **Suite ID:** `hancore.shibumi`; the selectable bar is `hancore.shibumi.bar`.
- **Type:** Customized community suite, maintained in a separate public fork; original license/attribution retained. All 24 interdependent plugin roots remain suite-lifecycle managed.
- **Original upstream:** `https://github.com/HANCORE-linux/Shibumi-Shell.git`
- **Installation source:** `https://github.com/priyeshbhawsar15/Shibumi-Shell.git`
- **Pinned commit:** `1b5238098231c7fd842fc32a10e049c95696ebcf` (branch `fix/status-width-oscillation`, on top of `c8c5252b14cb42580ee4c5a47f142cb00434fd67` from `maintenance/upstream-2026-12-12`, which merges upstream release `v0.2.9` / `46619f6a5f119cd6d431e34fdc1e25f1d3bc0e53` (main `1786b02`) into `5d7f426fb65fc5abf1f2139afffd2a43489294d2` from `fix/extra-pill-hidden-widget`, on top of `bf82e069280c6c69d11f0244368c83a94fa335f9` from `fix/bar-side-margin`, on top of `4ea57ea75427d5e1d590d71b554f635a960090a4` from `maintenance/upstream-2026-12-04`, which merges upstream release `v0.2.8` / `93cf820c368702c9d7cce3b9dd8b9581db9d82b8` for Omarchy `4.6.0-1` into the previous fork pin `f0fd67c21c5d582a1c2c1c614b43fa700d1fa0eb`; not a new upstream release).
- **Bar shaking fix (2026-12-24):** On the 1.6x main monitor the whole left side of the bar, most visibly the workspace indicator, kept moving by up to 3 pixels. The status pill took its width from icon edges snapped to screen pixels, so its width depended on its position, while the fork hangs the left region off the notch, so its position depends on its width. Shibumi's own guard only rejects an immediate return to the previous width, and longer cycles got past it. `1b52380` measures the icon gaps from unsnapped positions inside the pill. An offscreen regression test runs the real widget at 1x, 1.25x and 1.6x; the previous code keeps resizing at all three. The Python suites, the status plugin regression and the AUR scaffold check pass; the full contract suite was not run. Installed on the desktop (Omarchy 4.6.2-1) on 2026-12-24, which also brought in v0.2.9: the workspace marker stayed on the same pixels in 200 consecutive captures of the main monitor's bar, where it previously moved every few frames.
- **Upstream maintenance (2026-12-13):** Each delivery phase (branch, commit, push and pin) was separately approved. Upstream `v0.2.9` makes quick-access follow Omasnap's screenshot directory and keeps third-party widget order during V2 layout reconciliation (this bar uses V1), and bumps the suite to 0.2.9. In fork-modified files upstream changed only version strings, so the personal bar, media, monitor and layout behaviour is unchanged. Conflicts were limited to the predecessor admission lists: upstream's `source-0.2.8` and `public-0.2.9` come before the fork's entries, the installed `5d7f426` payload (matched against the live install record and files) is admitted as `fork-extra-pill`, and the fork's release fixtures now name the `v0.2.9` release commit. Python suites (408), personal presentation, AUR scaffold, picker-helper and extra-pill regressions pass, and a read-only `repair --dry-run --keep-layout` admitted the live `5d7f426` install. The host moved to Omarchy 4.6.1-1, which Shibumi's 4.6.0 baselines reject as content drift, so shell fixtures ran against Omarchy source `1b37ae9` (the 4.6.0 parity baseline); 4.6.1 itself is not yet a recorded Shibumi baseline. The contract script's output was identical for `5d7f426` and the merge but stopped early on both, because the scratch copies were not Git checkouts. Installed on 2026-12-24 as part of `1b52380`.
- **Extra-widget pill fix (2026-12-08):** Omarchy 4.6's migration `1795709363` adds the Shure MV7+ panel (`omarchy.mv7plus`) to the bar's right side. It hides itself while no MV7+ is connected, but the fork's `BarSection` still drew the background pill it puts behind extra widgets such as hyprmoncfg, leaving an empty 6px outlined sliver at the right end of the bar. `5d7f426` collapses a slot to zero width while its widget is hidden, so neither the pill nor its gap is drawn, and the pill returns when the widget shows. An offscreen regression test runs the real `BarSection` beside a stub widget slot, and the installed `bf82e06` payload is recorded as the `fork-bar-side-margin` repair predecessor. Python suites (408), the AUR scaffold check and the lifecycle dry-run pass.
- **Bar layout fix (2026-12-08):** Installing `4ea57ea75427d5e1d590d71b554f635a960090a4` showed the top bar's left and right widget groups stacked on the left edge. Upstream `b4ec4c2` had removed `BarSurface`'s `sideMargin` as unused, and the v0.2.5 merge took that removal without a conflict, but the fork's notch layout clamps both regions to it; the missing property read as `undefined` and both regions got an x of NaN. `bf82e06` restores the declaration as it was in `5eb47d1`, adds a test that fails when `BarSurface` reads an undeclared member, and records the installed `4ea57ea` payload as the `fork-v0.2.8-merge` repair predecessor. Python suites (408), the AUR scaffold check, the bar-host regression and the lifecycle dry-runs pass.
- **Upstream maintenance (2026-12-08):** Each delivery phase (branch, commit, push and pin) was separately approved. v0.2.6–v0.2.8 add lifecycle/backup fixes, network, audio and picker fixes, tray-drawer embeds, an opt-in `accent` theme colour (this config keeps `color01`, and its tray is empty, so neither changes the bar) and the Omarchy 4.6.0 host contracts. The bar probe keeps its separate bar-off/auto-hide report but now runs without a login shell, as upstream does. The bar window keeps its 380px notch height and the fork's bar-strip input region (`barInputRegion`); upstream's empty region replaces it under a fullscreen window outside edit mode, so a hidden bar no longer takes edge clicks from fullscreen apps. Python suites pass (406), as do the lifecycle dry-run, AUR scaffold check, bar-host-registry, personal presentation and gaming-visualizer tests. Upstream shell regressions that fail only on the fork assert stock behavior the fork deliberately changes: bar-height window, auto-hide's zero reserve and translucent tokens; swapping the fork's tokens into pristine upstream reproduces the workspace-geometry failure. A read-only `repair --dry-run --keep-layout` admitted the live `5eb47d1` payload without changing state.
- **Upstream maintenance (2026-11-20):** Each Shibumi delivery phase (branch, commit, push) was separately approved. Upstream moved the bar to an edge-local window with a separate edit backdrop; the fork keeps that backdrop but sizes the horizontal bar window for its 380px expanded now-playing notch, with its click-through input mask, 8px auto-hide reveal strip and hover sensor. Surfaces stay opaque (frost forced off), the bar probe still reports bar-off and auto-hide separately through upstream's host paths, and upstream's center-rounding fix is taken. `WidgetSlot` ignores a late `loadedOwnersChanged` once its context is gone, which the fork's pill wrapper in `BarSection` otherwise triggered during teardown. The previously installed `5eb47d1` payload is recorded as the `fork-notch-width` repair predecessor (identity matched the live install record), and a read-only `repair --dry-run --keep-layout` from the new checkout admitted it without changing live state.
- **Startup fix:** The published `fix/registry-prime-early-deadline` branch stops the bar staying hidden after a mistimed startup registry prime, seen on an autologin boot where the 7-second deadline fired after 606ms as the session lock engaged. A deadline that fires early now waits out the time really remaining, and a replacement Bar that arrives after a real timeout still completes the prime. It also records the previous `19ee5f70cf3763be9c0dcbc663c459bd4118841a` payload as a repair predecessor so existing installs can upgrade.
- **Widget settings fix:** The published `fix/widget-settings-arrays` branch hands widgets a deep copy of their settings, because passing entries through a `Repeater` turned nested arrays into values that fail `Array.isArray`. Omarchy's Elsewhen world clock read its cities that way, decided it had none, and overwrote them with its defaults whenever it reloaded. The branch also records the earlier fork payloads as repair predecessors, and tells center widgets, including those outside G8, the width really available inside the notch, less its curved edges and any now-playing art and visualizer.
- **Modifications:** The fork owns the centered bar, optional configured-main-display filtering (switched off here by an empty `presentation.mainMonitorDescription`, so every monitor shows the same bar), compact media notch, album-art/visualizer/expanded controls, opaque theme-token surfaces and non-click-consuming auto-hide reveal sensor. It adds supported `install/activate --user-layout`, `repair --keep-layout` and `presentation.mainMonitorDescription` APIs while preserving exact payload identity and transactional predecessor admission. Media presentation consumes the existing Shibumi media service; no additional player owner, username-specific helper, Jellyfin polling process or credential-bearing `/tmp` art cache is deployed. Bluetooth remains the supported G15 slot; the native media slot is visually displaced, not its required service disabled. The published `gaming/visualizer-pause-20261025` branch adds a process-shared, event-driven watcher for Gaming Mode's version-1 journal. Valid same-session `pauseDecorations: true` stops only the decorative media animation; playback, media controls, appearance and geometry remain intact. Hidden bars also stop this loop. Personal configuration explicitly retains the hidden `hancore.shibumi.media` service when G9 is displaced, so the normal notch/visualizer still works; it does not add a visible widget. The producer can opt out with `pauseDecorations: false`; malformed/missing/unsupported/foreign-session hints restore normal behavior. No second media owner or polling process is added. Source/UI/tests live only in the fork; obsolete setup-repository copies were removed. Checkout path is `~/.local/share/shibumi-shell/<exact-commit>/`.

### Behavior and compatibility

The setup uses the fork's user-layout lifecycle: installs/activates the complete suite transactionally, preserves independently configured widget layout, and records the prior bar for suite-managed return to stock Omarchy. It never patches transaction-owned payload files after installation. The suite owns its 24 plugin directories, the `hancore.shibumi.state` entry in `~/.config/omarchy/shell.json`, and `~/.local/state/shibumi/` transaction and recovery state. It also adds reversible Omarchy menu routing for its theme and wallpaper pickers. It does not add Hyprland keyboard shortcuts.

Do **not** run `omarchy plugin add`, `omarchy plugin update`, `omarchy plugin disable`, or `omarchy plugin remove` against individual Shibumi directories. Use the suite lifecycle only; individual changes can break its verified ownership, recovery, and inter-plugin dependencies.

The v0.2.8 merge evidence is under *Upstream maintenance (2026-12-08)* above; it has not yet been installed or visually checked on this desktop. The earlier v0.2.5 merge passed `git diff --check`, `test_package_release` (27), `test_shibumi_suite` (184), `test_lifecycle_admission` (40), `test_shibumi_health` (78), `test_shibumi_manager` (45), `test_widget_settings` (2), the third-party integration, host-registry-prime and bar-host-registry regressions, and the AUR scaffold check. The live Wayland runtime test and the pinned-Omarchy host compatibility gates were not run (their historical checkouts are absent), and the merge has not yet been installed or visually checked on this desktop: run `./install-shibumi-shell.sh` from an unlocked session and check the notch, auto-hide and side-monitor bars. The earlier gaming-visualizer patch passed 291 Python source/lifecycle tests, isolated actual-animation/file-watch tests, shared-source checks and AUR scaffold validation before its branch commit was published. Its public pinned CLI contract is checked by setup CI. Live transactional repair preserved the exact bar object, display configuration and plugin enable flags, with one production Quickshell process; the new watcher consumed an actual running Halo session. Full historical host gates could not run here: this machine is Omarchy 4.0.6 rather than the pinned 4.0.3 baseline, and historical source checkouts are absent. Post-deployment silent-MPRIS running/paused/running validation reproduced a large reduction in shell rendering overhead and restored plugin/desktop state; see the [live report](docs/reports/quickshell-visualizer-validation-20261025-173529.md). The silent fixture does not establish real-audio playback acceptance, and controlled game frame-time acceptance remains pending. This does **not** establish clean-VM, physical multi-output, theme/DPMS or authenticated lock acceptance. Upstream's original host-validation boundary remains revision-specific. No upstream tag, binary package or AUR release was published by this integration. An active unlocked session and verifiable lock IPC are still required. Do not manually edit suite state, lifecycle journals, marker hashes or managed payload.

### Dependencies and lifecycle

`install-shibumi-shell.sh` installs missing source-workflow runtime packages through Omarchy: Git, Python, jq, curl, NetworkManager, power-profiles-daemon, upower, xdg-utils, libnotify, wl-clipboard, and the required Material Symbols, JetBrains Mono Nerd, Noto CJK, and Adwaita fonts. Optional Shibumi integrations, such as CAVA, GPU telemetry, video thumbnails, and btop, are not installed automatically. The managed `priyesh.indicators` override keeps inactive indicators hidden at rest, animates them open on hover, keeps the expanded pill open while the pointer crosses either active or inactive indicators, and collapses it only after the pointer leaves the complete indicator area.

- **Install or re-enable:** `./install-shibumi-shell.sh` — enables Omarchy’s required built-in `omarchy.lock` service when necessary, verifies its status endpoint, runs upstream’s source dry-run, then installs and activates the 24-plugin suite. It must run in an active, unlocked Omarchy desktop session; the suite safely drains and restarts the shell.
- **Disable:** `./install-shibumi-shell.sh --disable` — runs upstream `deactivate`, restores the stock Omarchy bar, and retains the suite payload and settings for later reactivation. Shibumi owns no Hyprland shortcuts.
- **Remove:** `./install-shibumi-shell.sh --remove` — backs up Shibumi state plus the shell/menu configuration to `~/.local/state/arch-setups/backups/shibumi-remove-<timestamp>/`, then runs upstream’s transactional uninstall and removes the pinned checkout.
- **Update:** Do not update from upstream `main` blindly. Request maintenance: review a compatible tagged release (the fork's own repository rules require separate approval for branch, commit, push and pull-request phases), test the suite lifecycle and this host, then update the pinned tag/commit and this documentation together. The upstream release must explicitly support the installed Omarchy version before this pin is advanced. The explicitly authorized `19ee5f7` personal development patch is recorded above with scoped live evidence and blocked historical qualification; it is not a new upstream compatibility boundary or general permission to waive future qualification.

## Personal Indicators

- **Plugin ID:** `priyesh.indicators`
- **Type:** Private, independently managed adaptation of Omarchy's built-in Indicators; the original MIT license and attribution are retained. Built-in plugins stay package-managed.
- **Original upstream:** `https://github.com/basecamp/omarchy` (`omarchy.indicators`, Omarchy 4.0.4 baseline).
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-indicators.git` (private; authorized HTTPS Git access required).
- **Pinned commit:** `f159ed5d870c7b402a4885ad1c72236620819e0f`.
- **Modifications:** Personal indicator presentation preserves clone identity and the original reminder-refresh IPC route. Its source, license and contract test live only in the independent repository, not in copied setup QML.
- **Dependencies/conflicts:** Active Shibumi and Omarchy indicator UI/services; do not install another clone into the same owned bar slot. No new global shortcut or extra shell process.
- **Install/re-enable:** `./install-indicators.sh`; also explicitly registered after Shibumi in `install-all.sh` and selected by the personal profile, not the safe profile. A historical unversioned clone is archived before migration.
- **Disable/remove:** `./install-indicators.sh --disable` restores only the owned layout; `--remove` first privately archives checkout/layout/shell state, then removes the custom plugin. Successful actions remember the selection. Unrelated layout and package-managed originals remain intact.
- **Update:** Review/retest the upstream baseline in its separate repository, publish the authorized commit, and update installer/source lock plus these docs together. Never install an unpublished placeholder pin or silently update to branch HEAD.

## Per-monitor Workspaces for Shibumi

- **Plugin ID:** `mmsbrggr.per-monitor-workspaces`
- **Type:** Customized community plugin, kept as a separate public fork.
- **Original upstream URL:** `https://github.com/mmsbrggr/omarchy-per-monitor-workspaces`
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-per-monitor-workspaces.git`
- **Pinned commit:** `cfaea278b09f326088cc929a83429d89929ea9c8` (`v1.3.0-shibumi.1`, branch `omarchy-native-workspaces`)
- **Upstream status (2026-11-20):** Upstream archived the repository on 2026-11-05 because Omarchy 4.5 builds this in. Its remaining commits are the slot-ID/hotplug migration you declined and archive notes, so the pin stays put; there is no further upstream to follow.
- **Local modifications:** The fork keeps upstream's MIT attribution and only the widget. Upstream's named workspaces, Lua actions and keymap are removed, because Omarchy 4.5 provides per-monitor workspaces itself and the two conflict. `Workspaces.qml` keeps the Shibumi-native pill and reads Omarchy's workspace blocks.

### Behavior and keyboard controls

Omarchy 4.5 gives every monitor its own workspaces 1-10, numbered in a block of ten in Hyprland's global numbering (1-10, 11-20, and so on) and tied to the monitor's make, model and serial in `~/.local/state/omarchy/monitor-workspaces`. Omarchy owns those workspaces, their keys and their hotplug handling. This plugin is only the bar display: each bar shows its own monitor's block, numbered from 1.

- Left-click a dot to go to that workspace on the bar's monitor, right-click to move the focused window there, and scroll to cycle through the monitor's workspaces.
- The `count` setting (five here) chooses how many dots to show. A higher workspace appears while it exists, so `Super+7` is not lost from the bar. Workspaces from an unplugged monitor appear after the dots with a monitor icon.
- Shibumi Control Center → **Bars** → **Workspaces** controls appearance, Marker Style and Visible Workspaces, as it does for Shibumi's native widget.

The plugin adds no shortcuts. These are Omarchy's:

- `Super+1…0`, `Super+Shift+1…0` and `Super+Shift+Alt+1…0` select a slot on the focused monitor or move the window there, following it or staying put.
- `Super+Tab`, `Super+Shift+Tab` and `Super+Ctrl+Tab` cycle within the monitor or return to its previous workspace.
- `Super+Shift+Alt+arrows` moves the workspace to a monitor and `Super+Shift+Ctrl+arrows` moves the window to one.

Moving to Omarchy's workspaces removed the old keymap's `Super+Ctrl+Alt+arrows` (focus a monitor by direction) and `Super+Ctrl+Alt+Shift+arrows` (swap two monitors' workspaces). Omarchy's `Ctrl+Alt+Tab` cycles monitor focus.

### Dependencies, conflicts, and lifecycle

This feature requires the active `hancore.shibumi.bar` and its `hancore.shibumi.state` presentation library, and Omarchy 4.5 or later. It replaces Shibumi's workspace presentation in the bar and does not change the workspaces themselves.

Numeric workspace rules conflict with Omarchy's blocks, so `hypr/monitors.lua` has none and blocks any from hyprmoncfg's generated file. See the hyprmoncfg section for its saved workspace plan.

- **Install or re-enable:** `./install-per-monitor-workspaces.sh` — validates and installs the pinned fork and configures it as Shibumi's workspace provider. On a machine that used the earlier named-workspace version, it also removes the old toggle and count files and sends windows from named workspaces to the same slot on their monitor. It requires an active Shibumi desktop session.
- **Disable:** `./install-per-monitor-workspaces.sh --disable` — disables the widget and restores Shibumi's native workspace widget. Omarchy's per-monitor workspaces stay in place, and that native widget does not understand their numbering, so it shows Hyprland's global numbers.
- **Remove:** `./install-per-monitor-workspaces.sh --remove` — archives the plugin's data under `~/.local/state/arch-setups/backups/per-monitor-workspaces-remove-<timestamp>/`, then disables and removes the pinned checkout.
- **Update:** Do not use `omarchy plugin update`; it follows a branch tip. Request maintenance instead: review and test a change in the fork, including bar rendering, clicks and scrolling on each monitor, and the enable/disable lifecycle, then update `plugin_commit` and this document together.

## hyprmoncfg: Multi-Monitor Manager for Omarchy

- **Plugin ID:** `crmne.hyprmoncfg`
- **Type:** Customized community plugin, kept as a separate public fork.
- **Original upstream URL:** `https://github.com/crmne/omarchy-hyprmoncfg.git`
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-hyprmoncfg.git`
- **Pinned commit:** `6c5d2018ab9827efb936845b635bbbdfb7de93bd` (branch `update/v2.17.1`, based on upstream `v2.17.1` / `88d667d0055d033215b2811f571cb638538bbfd5`)
- **Local modifications:** The bar icon takes its color from the Shibumi bar's `seal` token when the bar provides one, falling back to the bar's urgent color, so it matches the other Shibumi widgets. On v2.17.1 the fallback is written `Commons.Color.urgent`, as upstream's Qt 6.12 colour test requires.
- **Upstream update (2026-12-08):** Moved from `v2.3.5` to `v2.17.1`, approved by the user. The `v2.3.5` preview guard used Omarchy's `ScreenMoveRemap`, which Omarchy 4.6 removed, so the plugin's service failed to load (`ScreenMoveRemap is not a type`); upstream replaced it with its own `SurfaceRemap` in `v2.12.0`. The update also brings one-click Extend and Mirror, a rotate menu, profile Rename and rotation Calibrate, Follow global and Fullscreen (games) VRR modes, a Per display workspace strategy, translations, a fix for the compact panel freezing the shell on short screens, and deferred socket disconnection for the daemon-restart crash below. Upstream `v2.17.0` briefly installed hyprmoncfg from the plenty repository with its own `sudo pacman` commands; `v2.17.1` reverted to the `v2.16.1` flow, which installs only when you choose to from the panel, so this installer still owns the daemon package. Upstream's Node (293), both QML suites, `panel-open.py`, `socket-reconnect.py`, `baricon-geometry.sh`, `workspace-picker.rb` and `omarchy plugin validate` pass against Omarchy 4.6.

### Behavior and controls

Provides automatic multi-monitor profile layout switching on hotplug, lid open/close, and suspend events. Includes a spatial display editor with per-output scale, brightness, HDR, ICC color management, mirroring, rotation, and workspace planner. Matches monitors by make, model, and serial rather than connector port.

- **Install or re-enable:** `./install-hyprmoncfg.sh` — validates and installs the pinned `v2.17.1` checkout and enables the plugin in Omarchy shell.
- **Disable:** `./install-hyprmoncfg.sh --disable` — disables the plugin in Omarchy shell.
- **Remove:** `./install-hyprmoncfg.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/hyprmoncfg-remove-<timestamp>/`, then disables and removes the plugin.


**Workspace plan:** a workspace plan saved in a profile generates numeric rules and, on Omarchy 4.5, rebinds `Super+number`, `Super+Tab` and scroll over Omarchy's keys from a file that loads last. `install-hyprmoncfg.sh` therefore sets `workspaces.enabled` to `false` in every profile (backed up under `~/.local/state/arch-setups/backups/hyprmoncfg-workspace-plan-<timestamp>/`, with the saved rules kept) and re-applies the recommended profile without restarting the daemon. Re-enabling a plan in the hyprmoncfg UI brings the conflict back; rerunning the installer repairs it. hyprmoncfgd 1.28 also writes that takeover block with the plan disabled, for example into the layout it restores after rejecting a profile (which happens while a Sunshine stream has the side monitors landscape). It replaced Omarchy's workspace module, so Super + 2 opened global workspace 2, which belongs to whichever monitor owns 1-10. `monitors.lua` therefore loads the generated file with `o.workspaces` hidden, so neither its rules nor its rebinding can take Omarchy's workspace keys.

**Per display strategy:** `v2.16` adds a Per display workspace strategy, which gives each display workspaces 1-10 and, where the daemon names an Omarchy delegate, leaves them to Omarchy. It is saved as an enabled plan, so this installer turns it off like any other plan. Whether it can coexist with Omarchy's per-monitor workspaces has not been tested.

**Known issue, daemon restarts crash the shell:** this plugin holds a socket to `hyprmoncfgd`, and restarting the daemon segfaults Quickshell when that socket closes. It has happened on both restarts tested, with the same stack in `QObject::deleteLater` on the socket's disconnect path. The shell relaunches by itself in about five seconds and shows a crash dialog you can close. The installer restarts the daemon only when its settings file changes, and waits for the shell afterwards. A package update that restarts the daemon could trigger the same crash. Upstream `v2.11.0` and later defer the socket disconnect so this should no longer happen; its offscreen `socket-reconnect.py` test passes, but a live daemon restart has not been tested since the update.
## Lock Screen Explorer

- **Plugin ID:** `io.github.sirjul1337.lock-explorer`
- **Type:** Customized community plugin fork.
- **Original upstream URL:** `https://github.com/SirJul1337/omarchy-lock-explorer.git`
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-lock-explorer.git`
- **Pinned commit** `492928d178a4e35e975cd4be5c17675383559b0a` on [maintenance/upstream-2026-12-19](https://github.com/priyeshbhawsar15/omarchy-lock-explorer/tree/maintenance/upstream-2026-12-19) (also the fork's `main`), which merges upstream v2.2.2 into `9f4ffce32849350f9174a6c3bdbb9b944d3b2250` on [feature/desk-approve](https://github.com/priyeshbhawsar15/omarchy-lock-explorer/tree/feature/desk-approve), based on the installed HA power modes revision `2a72f0e6051760d8dd42f4852e7d5ff5197cea9c`.
- **Phone approval** uses the existing password PAM conversation when Desk Approve is paired and `./install-desk-approve.sh --phone` is active. The listener accepts only eight routing digits while the compositor lock is secure and the field is idle. No new keybinding. Preview, typing, FIDO2 key mode and unlock transitions reject requests. The passkey verifier still makes the decision. Use `--manual` on the Desk Approve installer to stop phone initiation or disable the plugin to remove the desktop listener. The login greeter has an independent listener, which an Omarchy greeter update turns off until it is reviewed. See [setup and recovery](docs/desk-approve.md).
- **Disable link-dropping outputs (`5adf1b2`, 2026-12-14):** adds `phasedPower.disableMonitors`. Once every output is dark at 100% tint, after the main is off, those outputs are disabled rather than DPMS-off, because a disabled output stays off through its link drops. On wake the main is lit first and `hyprctl reload` restores them; a `disabled.json` journal in `~/.local/state/omarchy/lock-explorer-power/` covers crashes and reboots. `keepLinkMonitors` takes precedence: an output in both is kept powered under the overlay. **Managed since 2026-12-14:** `monitor-layout.json` lists both Lenovo roles in `lockDisable`, and `install-lock-explorer.sh` and the monitor-layout deployment write them to `disableMonitors` (with `keepLinkMonitors: []`), so the Lenovos switch off properly once the main is dark instead of staying lit under black. Fresh installs seed the side tint at 100%, which disabling needs; a lower saved tint is kept and leaves them lit under that tint. Rerunning both installers on this desk reported no change, and Lock Explorer's live status shows `disableMonitors: [DP-5, DP-4]`. A full lock run (sides off at 300 s, back on wake with windows and workspaces in place) is still to be checked.
- **Session power modes (2026-12-13, rebased 2026-12-14):** `2a72f0e6051760d8dd42f4852e7d5ff5197cea9c` adds `omarchy-shell lock setPowerMode normal|off|sides-awake` (and `powerMode`, plus `powerMode` in `status`) for [Home Assistant screen control](#home-assistant-screen-control-scripts-not-a-shell-plugin). It works only while locked and is cleared on unlock. A mode overrides only the effective tints (`off`: 100%/100%; `sides-awake`: main 100%, sides 0%) and never writes `shell.json`. `normal` relights every output and restarts both countdowns, `off` applies phase `both` immediately, and `sides-awake` applies phase `main` after lighting only the sides through the new `display-power.py enable <outputs...>` action, queued on the same serialized helper. That action first restores sides that `disableMonitors` took off (a reload, with the main left dark), then for a few seconds re-wakes any that hyprmoncfgd puts back to sleep as a link flap. The settings-change re-arm still keys on saved settings only, so a mode switch does not wake the main output. In `off` mode, `keepLinkMonitors` outputs stay powered under full black and `disableMonitors` outputs are disabled at once; `sides-awake` never disables them. 168 Node and 40 Python tests pass and `Service.qml` parses (`qmlformat`). Installed and IPC-checked on this desk on 2026-12-14 (`powerMode` → `normal`; `setPowerMode` while unlocked → `not-locked`, shell restarted cleanly); a live lock run of each mode is still pending. Earlier bases of the same change: `0934e8a` (`feature/ha-power-modes`), `656fc80` (`feature/owe-lock-feed-ha-power-modes`), `065ec38` (`feature/ha-power-modes-v2`); none is pinned.
- **Side monitors stay on the link (2026-12-14):** The Lenovos sit behind DP→HDMI adapters. About 7 s after DPMS turns one off, it drops its link and comes straight back, and Hyprland lights the re-added output. The fork's five-second reconcile and hyprmoncfgd's link-flap handling ("display link flap during sleep; keeping displays asleep") then turned it off again, so through a whole lock both Lenovos reconnected every ~8 s. The journal showed this thousands of times a night. Every reconnect rebuilt the shell's windows for that monitor (bar, dock, notifications, widgets, lock surface), restarted OWE's playback and lock feed for it, and coincided with Quickshell growing from about 0.6 GB to 1.1 GB of private memory over a long lock. Isolated tests found no single leaking part: 150 virtual-monitor plug/unplug cycles unlocked, and 60 under a test lock with Lock Explorer's real designs and OWE's lock feed, all stayed flat. So the fix stops the loop instead. `a790413` adds `phasedPower.keepLinkMonitors`: at 100% tint those outputs keep the full black overlay with their lock video paused, and neither DPMS nor DDC touches them. With the sides still lit, hyprmoncfgd never sees every display asleep, so its flap handling stays out too. The trade-off: during a lock the Lenovos show black at their normal backlight instead of switching off, because DDC cannot reach them to dim it (brightness reads time out on both). That is why the managed setting is now `disableMonitors` (above); `keepLinkMonitors` remains available through `lockKeepLink`.
- **OWE lock feed (2026-12-09):** `feature/owe-lock-feed` makes the lock screen show the same wallpaper as the desktop now that OWE draws it. When Omarchy's background is a video, the lock reads it from OWE's lock feed (`Owe.LockFeed`, package `owe-lockfeed`) instead of decoding it again: `designs/SpanFeed.qml` draws the feed whole on DP-6 and as consecutive crops across DP-5/DP-4 with the same viewport as the spanned stills, above the wallpaper and below the dim/vignette layers. Until the first frame arrives, a 3840px poster frame (`lock-poster.sh`, cached in `~/.cache/lock-explorer/poster/`) shows underneath. Stills span the same way. The `wallpaper-controller restore` call on unlock is removed, since OWE keeps the desktop running. The older QtMultimedia lock-video path (`video` setting, `designs/SpanVideo.qml`) is kept for upstream compatibility but no longer used here: the installer clears `video`. Node (154) and Python suites pass and every changed QML file parses; desk acceptance of the lock is pending.
- **Upstream maintenance (2026-12-19):** `492928d` merges upstream `main` at `29f7225` (v2.2.0–v2.2.2) cleanly: a Community tab with seven community designs and Blue Screen, lock screens a theme brings along (offered in the explorer, marked, and never run until you choose one; theme-follow and rotation skip them), and Glance as a second face-unlock backend (neither Glance nor Howdy is installed here). The existing design, spanned video, wallpaper restoration, power modes, brightness recovery, OWE lock feed and Desk Approve are unchanged. Node (185 of 186), Python (40), QML syntax (124 files), security and upstream's extra checks pass; the one failing Node test, `a theme file that maps to the id of one of yours is not copied` in the opt-in theme-designs feature, fails identically on pristine upstream v2.2.2. The fork's `main` was fast-forwarded from `7f0da01` to this merge. Not yet installed or desk-tested.
- **Upstream maintenance (2026-11-20, refreshed 2026-11-27 and 2026-12-08; pinned 2026-12-08):** Branch `maintenance/upstream-2026-11-20` at `47a9a8a26ebc41c0215dba5a2553b5ffccd0fdf0` merges upstream `main` (v2.1.0: password-field auto-repeat filtering, omarchy-splash detection for Omarchy 4.6, per-monitor previews, an input-monitor setting, portrait fitting and multi-monitor focus reclaim) into this fork. The Companion design keeps the fork's unblurred wallpaper so the spanned video stays crisp; upstream's new unlock-clip cover only runs when a `sting` is configured, which this setup does not do. It still keeps the `phasedPower` per-output schedule (timeouts, tint, DDC power-off, brightness recovery), the spanned lock video (moved to `designs/SpanVideo.qml`, loaded by URL only while its window is mapped), wallpaper restore on unlock and the selected-card-only explorer video. Upstream's rewritten blank/wake path stays bypassed while `phasedPower` is set; resume from suspend therefore re-lights the panels on input, as before. Its Python (22) and Node (146) suites pass, and every changed QML file parses. Upstream's post-wake dark-output log hangs off its own wake path, so it stays inert under `phasedPower`. Pinned and installed at the user's request before desk acceptance; an authenticated lock/unlock still has to confirm DPMS and DDC power-off/wake on all three outputs, brightness recovery and the spanned video. If it fails, return the pin to `6b0167d45689e45cb05f50bbb0288942984e4b79`. The separate live-wallpaper worktree (`feat/live-gpu-wallpapers`) is based on the old pin and will need rebasing onto it.
- **Local modifications:** The fork adds native QtMultimedia video wallpaper playback to `designs/Wallpaper.qml` and `designs/VideoWallpaper.qml` so all built-in designs play active video wallpapers seamlessly, spans video wallpaper playback across the configured secondary monitors (`DP-5` and `DP-4`) using actual logical monitor positions and sizes with `VideoOutput.PreserveAspectCrop`, leaving main `DP-6` independent (since `014ad1c`, through OWE's lock feed rather than its own decoder; see above), adds opt-in per-output locked idle power management with compositor activity detection instead of QML pointer-change wakeups, enables crisp video playback on side monitors (`designs/Companion.qml`), and optimizes Explorer grid preview performance by decoding video only for the currently selected card while unselected cards display static background thumbnails.

Live scene/web wallpaper support is being developed separately under the
[approved design](docs/system-design/live-lock-wallpapers.md). It is unreleased
and is not included in this installation pin. Its source-failure notification
now uses the controller's positional source ID and session lease token;
regression checks run without touching the installed shell. Worker startup,
GPU buffer lifetime and bridge consumer-mask handling still block publication,
installer integration and activation. The unpublished renderer builds and its
protocol, Qt GPU-import and sandboxed engine suites passed on 2026-10-14 with
the active Wayland session supplied to Qt. Separate fence-aware RGB checks
confirmed animated scene and offline White Tree web pixels. These checks cover
the renderer; the native bridge still starts before final GPU/stream
configuration and can retain textures from a previous source. Its existing
passing tests do not establish safe source replacement. The bridge has exhausted
its two delegated fix rounds; the installed plugin and pins remain unchanged.
Read-only architecture reassessment on 2026-10-14 confirmed that configuration,
worker identity, consumer registration and GPU resource lifetime are coupled in
the bridge's mutable current-broker state. The proposed revision is a session
coordinator that starts workers from complete configuration snapshots and binds
every buffer/import/release to its originating worker session. It also needs
asynchronous retirement and actual multi-window GPU item tests; this ownership
approach was approved on 2026-10-14; its [written lifecycle revision](docs/system-design/live-lock-bridge-lifecycle.md)
and [implementation plan](docs/superpowers/plans/2026-10-14-live-lock-bridge-lifecycle.md)
were approved, and implementation is authorized, beginning with the immutable
epoch runtime. Acceptance and installation remain pending. The native build, ten
existing bridge checks and twelve source-failure/span checks passed again, but
these checks do not establish GPU item lifecycle safety.

The initial immutable epoch runtime was reviewed on 2026-10-14. A fresh native
build and both CTest suites passed (2/2), but source review found missing
replacement/reaping barriers, incomplete device and buffer validation, and an
out-of-bounds release-fence poll path. After the first fix round, a fresh native
run (2/2), JavaScript/Python regressions (37/20) and an independent ASan/UBSan
runtime run passed. A direct production-code probe still reproduced reused
registration tokens, invalid membership after removing a stream's sole
consumer, visibility sent before the handshake, and retry before its delay.
Source review also found that error/quarantine notifications could open the
replacement gate without confirmed process exit. After the second and final
runtime fix round, the four original direct reproductions pass, both native
suites pass (including 14 runtime cases), the 37 JavaScript and 20 Python
regressions pass, and an independent ASan/UBSan run with leak detection passes
without suppressions (FD baseline 5, final 5).

Runtime acceptance is still blocked. Further direct production-code checks on
2026-10-14 reproduced rejection of consumers sharing the same GPU with distinct
window/context serials (`spawns=0`, device mismatch) and permanent replacement
gating after a launcher exception (a subsequent valid source leaves launch
attempts at 1). `SessionCoordinator` compares context serials as if they were
GPU identity; `WorkerSession::isReaped()` returns false for an attempt that
failed before launching a child. Source review also found that reaped error
epochs remain in the retiring map, and quarantine continuation never updates
the epoch's reap state or reports completion. On resumption, the previous
`/tmp/live-lock-parent-review-20261014/` artifacts were absent. A fresh runtime
build and CTest run passed (1/1), but a rebuilt production-code probe reproduced
both failures: same-GPU/different-context registration gave zero spawns and one
error; after a pre-child launch exception, a new valid source still left one
launch attempt and a retiring epoch. The replacement probe source is
`/tmp/live-lock-runtime-reassessment-20261014.cpp` (temporary verification
artifact, not an installation dependency). The completed read-only
reassessment confirms these are implementation violations of the approved
design; a further redesign is not warranted. Parent review also confirmed
that error epochs stay in the retiring map and that the quarantine reaper
never publishes completion. Required corrections are to compare GPU identity
independently of each window's context serial, recognize completed launches
that created no child, and notify/prune retirement only after confirmed
process cleanup. Acceptance must cover distinct contexts on one GPU,
launch-failure recovery, removal of reaped error epochs, and late quarantine
completion without opening the replacement gate early. No third fix round
or replacement work unit was started. The runtime's two fix rounds are exhausted;
GPU-item reconstruction and lifecycle acceptance have not started. The
installed plugin and exact installation pin are unchanged.

### Behavior and controls

Provides custom lock screen designs, a preview/picker overlay to switch between lock screens, and a designer overlay to build custom lock screens. Accessible from Omarchy Menu (**Style › Lock Screen Explorer**).

Managed `wallpaperSpanGroups: [["DP-5", "DP-4"]]` on the plugin entry in `~/.config/omarchy/shell.json` fixes the former hardcoded DP-6/DP-4 span. DP-6 shows the complete lock wallpaper; the two portrait sides show consecutive crops from one canvas. The mapping respects monitor positions, dimensions and scaling, and a lone connected side falls back to the complete image. Set `wallpaperSpanGroups: []` for independent playback everywhere; running the installer restores the managed pair. Lock design and boot video are preserved; the lock wallpaper is Omarchy's current background (OWE), so it always matches the desktop. Geometry regression tests and live wallpaper-only previews were verified on all three outputs; an actual authenticated lock/unlock visual check remains user acceptance.

Managed `phasedPower` on the plugin entry in `~/.config/omarchy/shell.json`: main **DP-6** defaults to **60 seconds / 100% tint (power off)**; sides **DP-5/DP-4** default to **300 seconds / 100% tint**. Open **Lock Screen Explorer → Settings → Monitor timeouts and tint** to edit each group's timeout (1–3600 seconds) and tint slider (0–100%). The deadlines are independent, measured from locking or last compositor input activity, so either can expire first. 0% adds no overlay; 1–99% overlays literal optical black above all content without intercepting input or changing hardware brightness; 100% powers that group off and pauses its lock video. The Lenovos (`disableMonitors`) stay lit under full black until the main is also dark, then are disabled as outputs; `keepLinkMonitors` outputs would stay powered under full black. All outputs use Hyprland DPMS; a direct hardware test confirmed both Lenovo backlights turn off completely without DDC. The main deadline also applies with multi-monitor mode disabled; it does not depend on side-monitor DDC communication. Activity/unlock wakes the outputs, clears overlays and restarts both deadlines. Changing these settings resets the countdowns; unrelated settings and wallpaper rotation do not. Aether-themed content remains underneath the optical overlay.

Persisted fields are `mainTimeoutMs`, `sideTimeoutMs` (milliseconds), `mainTint`, `sideTint` (integer percentages), alongside `main`, `sides`, managed `disableMonitors` (the `lockDisable` roles: outputs disabled once every output is dark), managed `keepLinkMonitors` (the `lockKeepLink` roles, empty here: outputs that stay powered under black at 100% tint), and managed `ddcPowerOffMonitors: []` (DDC power-off disabled because both Lenovo outputs reject DDC reads/writes even while awake). The installer migrates old timeout values, seeds a 100% side tint when none is saved, removes the obsolete `offMs`/`dimMs`/`overlayOpacity` fields, and preserves valid user edits on subsequent runs. Script controls: `omarchy-shell lock setDisplayPowerSetting <field> <value>`; status includes `displayPowerSettings` and `powerPhase`. Removing `phasedPower` while unlocked restores legacy global blank controls. Disabling/removing the plugin removes its settings UI and timed behavior; lifecycle scripts require an unlocked session and wake the outputs first.

Requires Hyprland Lua DPMS and Quickshell; no new package or shortcut. The existing Python/ddcutil helper retains recovery of any pre-update brightness saved in `${XDG_STATE_HOME:-~/.local/state}/omarchy/lock-explorer-power/`; percentage tint no longer changes DDC brightness. For legacy opt-in hardware-off installations only, the helper persists DDC bus addresses in `power.json` before sending write-only VCP D6=5 hardware off. Wake first enables DPMS, then sends D6=1 to saved buses with initial DDC probes bypassed; on-state readback is required before removing each recovery record. This also runs during confirmed-unlocked startup and disable/removal. Failed outputs retain recovery state and do not skip the other side. Saved bus addresses are wake-recovery records, not proof of successful power-off: subsequent off attempts reuse them and bypass initial DDC probes, which can fail after DPMS blanking. Failed locked power phases retry at most twice with a two-second delay; activity or a changed phase supersedes the retry. The managed setup no longer opts into these DDC off writes. Legacy hardware wake failures retain recovery records and emit warnings, but no longer fail the successfully completed DPMS wake: otherwise the wake barrier would prevent every subsequent main/side timeout, including main-only mode. While locked after a deadline is applied, a five-second reconciliation checks actual DPMS state and reasserts off only for awake, enabled outputs in expired 100%-tint groups. It does not reset deadlines, act while unlocked, wake disabled sides, or touch outputs already asleep; commands share the existing serialized power process, so pending activity/unlock wake takes priority. This also covers a lone main output in single-monitor mode. Live inspection found DP-5 on despite phase `both`, with no helper error; manually reasserting DPMS returned all three outputs to off. The updated helper passes 22 Python and 30 JavaScript tests; direct side-monitor DPMS backlight-off was user-confirmed, but full-duration lock/wake and main-only acceptance remain pending. Conflicts with other display-power daemons. The settings, geometry and hardware-command regression suite, QML controls/facade checks, and live hardware helper off/wake cycle are verified; full-duration lock/wake/suspend/hotplug acceptance remains separate.

- **Install or re-enable:** `./install-lock-explorer.sh` — installs `owe-lockfeed` if missing, validates and installs the pinned checkout, clears the old `video` lock-video setting, enables the plugin in Omarchy shell, and registers its menu shortcut.
- **Disable:** `./install-lock-explorer.sh --disable` — disables the plugin in Omarchy shell and removes its menu shortcut.
- **Remove:** `./install-lock-explorer.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/lock-explorer-remove-<timestamp>/`, then disables and removes the plugin.

## Omaland (Hyprland Visual Look & Feel Editor)

- **Plugin ID:** `bobbynicholas.omaland`
- **Type:** Customized public community fork; upstream license/attribution retained.
- **Original upstream URL:** `https://github.com/bobby-nicholas/omaland.git`
- **Installation source:** `https://github.com/priyeshbhawsar15/omaland.git`
- **Pinned commit:** `8a9866dad141275c331d5a127fc5aefd6ec31a58` (fork `main`; merges upstream `main` at `729a66360eee9fcf37e7acb6318b54fb45f03256` into the personal-module fork; `node test/run.js` passes).
- **Upstream maintenance (2026-12-26):** Takes upstream's Qt 6.12 fix: theme colours are referenced as `Commons.Color`, because Qt 6.12's own `Color` type otherwise shadows the Omarchy singleton and the panel loses its colours. The merge was clean, the fork adds no unqualified `Color` references, and the `looknfeel.lua` block and its migrations are unchanged. Not yet installed on the desktop.
- **Upstream maintenance (2026-12-08):** Adds upstream's Omarchy 4.6 support and Hyprland 0.57 options. On 4.6, reading `looknfeel.lua` no longer crashes on `hl.get_config` (which had emptied the animation baseline, greyed out Speed and let the next save drop the block's animations). The block now stores animation speed as the `omaland_animation_speed` multiplier over Omarchy's shipped timings, so Omarchy retimes keep the user's multiplier; older blocks are migrated once to the multiplier with the same motion. New opt-in rows: Wobble (switch, intensity, stiffness, damping) and Blur Style / Follow transparency, each shown as needing a newer Hyprland when this one lacks the option. The fork keeps every managed line in `looknfeel.lua`: the service's window and animation migrations both target it, and the animation migration waits for the window migration to settle so the two never write the file at once. This machine's `looknfeel.lua` has no Omaland block yet, so nothing is migrated here. No live desktop installation was performed.
- **Upstream maintenance (2026-11-20):** Adds upstream's Omarchy 4.5 support and the user-approved **Keep media opaque** switch (on by default; upstream issue #11). Once an opacity slider is below 1, windows Omarchy keeps solid (video, image viewers, games, VMs, picture-in-picture) are pinned at full opacity; switching it off lets them follow the sliders. On Omarchy 4.5, Full opacity is Omarchy's own **Appearance › Window Opacity › Opaque** mode, and rows held by an active Appearance preset are shown locked with the menu item holding them. Earlier blocks are migrated once by the plugin service. Remains public by user choice. No live desktop installation was performed during this maintenance.
- **Modifications:** Declares and implements the personal-module contract for `hypr/looknfeel.lua`: every managed rule, including the media and Full opacity window rules, lives in that block, and the package-managed `hyprland.lua` entrypoint is never written. Upstream's one-time block migration was retargeted to `looknfeel.lua` accordingly, and its test that kept window rules out of `looknfeel.lua` was replaced by the fork's contract check. The Hyprland installer preserves user/Omaland appearance edits. Setup CI checks the exact published manifest contract.

### Behavior and controls

Provides a graphical panel for editing Hyprland's visual look and feel (gaps, borders, animations, blur, rounding) with live visual previews. Writes a managed block into `~/.config/hypr/looknfeel.lua`. That appearance module is seeded once and subsequent user/Omaland edits are preserved by full setup; merge deliberate repository appearance changes explicitly rather than overwriting those edits.

- **Open Omaland:** Omarchy Menu › **Appearance › Windows › Visual Editor** (search `Omaland`), or run `omarchy-shell shell toggle bobbynicholas.omaland`. **Appearance › Windows › Edit Look and Feel** opens `~/.config/hypr/looknfeel.lua` in the configured editor. Omarchy 4.5 removed the Style menu, so the installer removes its own former `style.hyprland.omaland`/`style.hyprland.edit` rows (and the `style.hyprland` parent only when nothing else is left under it).
- **Install or re-enable:** `./install-omaland.sh` — validates and installs the pinned checkout and enables the plugin in Omarchy shell.
- **Disable:** `./install-omaland.sh --disable` — disables the plugin in Omarchy shell and removes its owned launcher and menu rows; unrelated menu entries are kept.
- **Remove:** `./install-omaland.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/omaland-remove-<timestamp>/`, then disables and removes the plugin.

## Calendar Bar Widget

- **Plugin ID:** `tmn73.calendar`
- **Type:** Customized community plugin, kept as a separate public fork.
- **Original upstream URL:** `https://github.com/tmn73/omarchy-calendar.git`
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-calendar.git`
- **Pinned commit:** `d4d452d4fb801461bc517187ab0d551460c9b460` (branch `fit-announcement-to-width`, based on upstream `v0.2.1` / `08f5c01fb3b40322787ebfa9805429baa19beb5f`)
- **Local modifications:** The upcoming-event announcement fits the width its host allows. The title is shortened so the countdown stays whole. If a long clock format leaves the title no useful room, the clock shows only the time for the announcement, for example `4:20 PM · Engagement c… in 9 min`, then returns to the full format. The panel still shows the full event. A host that sets no width keeps upstream's behavior. The plugin has no setting for this, so it needs a source change.

### Behavior and controls

Provides a Google Calendar integration and clock/date bar widget in the center slot of the top bar. Shows your date/time, next meeting at a glance, and one-click Google Calendar meeting joining.

- **Install or re-enable:** `./install-calendar.sh` — validates and installs the pinned checkout, enables the plugin in Omarchy shell, and configures it in the top bar center slot.
- **Disable:** `./install-calendar.sh --disable` — disables the plugin in Omarchy shell and restores the stock Shibumi center clock.
- **Remove:** `./install-calendar.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/calendar-remove-<timestamp>/`, then disables and removes the plugin.

## AI Quota Monitor

- **Plugin ID:** `priyesh.omniroute-quota` (the ID, repository, file names and CLI keep the original `omniroute-quota` spelling so existing installs, settings and state carry over; no OmniRoute server is used)
- **Type:** Original plugin, maintained in its own repository.
- **Original upstream URL:** Not applicable; this is the original plugin repository.
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-omniroute-quota.git`
- **Pinned commit:** `d716f838222b25a688da81a8ea4ad2fe3cb0aa27`
- **Local modifications:** None. The plugin repository maintains the Omarchy collector adapter, the Claude Code fallback, the glass ring-card layout, the edge-docked collapse fix and the hotplug window lifecycle.

### Behavior and controls

Provides a live AI plan limits desktop HUD at the top of the right-hand column of the [side-monitor widget grid](#side-monitor-widget-grid) on the `side_right` display, above Home Assistant.

The numbers come from Omarchy's own agent usage collectors, the commands its built-in agents panel reads, run with `--limits-only`:

| Card | Omarchy collector | Shows |
| --- | --- | --- |
| GitHub Copilot | `omarchy-agent-usage-copilot` | Monthly premium allowance. Plans without one, such as Copilot Free, show as disabled. |
| OpenAI Codex | `omarchy-agent-usage-codex` | 5-hour and weekly windows |
| Claude Code | `omarchy-agent-usage-claude` | 5-hour session and all-models weekly windows |
| Antigravity | `omarchy-agent-usage-agy` | Gemini 5-hour and weekly windows; the bar is the tightest one |

- **Sign-ins and accounts:** each collector finds its agent's local sign-in (`claude`, `codex`, `gh`, `agy`), honours Omarchy's agent-account selection, caches the answer and reports rate limits, lapsed tokens and expired sign-ins. The plugin reads no credentials and calls no provider itself. A card whose agent is not signed in shows as disabled and is not counted in "signed-in providers". Numbers a collector kept past a failed check are marked "(last known)". Model-scoped windows never stand in for the account-wide ones. Missing telemetry stays unavailable.
- **Claude fallback:** Anthropic's usage endpoint readily rate-limits clients other than Claude Code, so when the Claude collector has no limits the helper asks Claude Code itself with `claude -p /usage`, through Omarchy's account dispatcher when present. That is a local command: it uses no tokens and saves no session.
- **Look:** a glass card titled "Agent limits" (see [Glass desktop widgets](#glass-desktop-widgets)) subtitled "Showing % left", with the four providers stacked as full-width panels. Each panel shows the provider and plan, then one line per limit window ("5-hour", "Weekly" or "Monthly"): when it resets, and "N% left", over a bar that is full when the window is untouched and shrinks as it is used. Bars and low values turn to the warning colour at 10% left and the urgent colour when exhausted. A provider that is not signed in is dimmed with the reason underneath.
- **Refresh:** startup and the refresh button run every collector. 30-second background polls reuse the last reading until `refreshIntervalSeconds` (default 120, minimum 60) has passed.
- **Dependencies:** Omarchy's agent usage collectors (part of Omarchy) and a sign-in for each card you want filled. `./doctor.sh` reports `readiness:ai-quota`: an error if the collectors are missing, pending if no sign-in file exists. It checks file presence only and never opens credentials.
- **Target screen:** `targetScreen` in the configuration below names the output and applies live; the monitor layout installer sets it. If that output is absent, the second screen, then the first, is used.
- **Configuration:** `~/.config/omarchy/omniroute-quota.json` (target screen, refresh interval, position, dimensions). Fresh installs seed only `refreshIntervalSeconds`. The installer removes the retired OmniRoute `endpoint`/`token` keys from an existing configuration, backing the previous file up under `~/.local/state/arch-setups/`, and ignores those keys in a `--settings` file. Other existing keys are preserved.
- **CLI helper:** `omniroute-quota {refresh|fetch|status|config}`.
- **Controls:** Pin overlays the card above apps; Auto-Hide slides it into the right display edge, leaving the same 14px hover target and 6×80px accent handle as the task widget. Both preferences persist in `~/.local/state/omarchy/omniroute-quota/settings.json`. The refresh button sits beside them in the header.
- **Blur:** `~/.local/state/omarchy/toggles/hypr/widget-glass-omniroute-quota.lua` for the `omniroute-quota-hud` layer.
- **Toggle visibility:** `omarchy-shell shell toggle priyesh.omniroute-quota`.
- **Install or re-enable:** `./install-omniroute-quota.sh` — installs the pinned checkout, seeds default settings, writes the blur rule, and enables the plugin in Omarchy shell.
- **Disable:** `./install-omniroute-quota.sh --disable` — disables the plugin, hides the HUD and removes its blur rule.
- **Remove:** `./install-omniroute-quota.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/omniroute-quota-remove-<timestamp>/`, then disables and removes the plugin.

## System Metrics HUD

- **Plugin ID:** `priyesh.system-metrics`
- **Type:** Original plugin, maintained in its own repository.
- **Original upstream URL:** Not applicable; this is the original plugin repository.
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-system-metrics.git`
- **Pinned commit:** `e8cbd011eef35883e79d20e334a324b3e69faec8`
- **Local modifications:** The original plugin now supports a reloadable `targetScreen` setting instead of a hardcoded DP-4 target; its source remains in the separate repository. The edge-docked collapse fix is maintained in the plugin repository.

### Behavior and controls

A glass card titled "System" at the foot of the left column of the [side-monitor widget grid](#side-monitor-widget-grid) on `DP-4`, 16px below Weather (see [Glass desktop widgets](#glass-desktop-widgets)). Displays:

- **Memory rings:** memory and graphics memory as rings in the AI quota cards' style, with the share used inside and used / total beneath.
- **CPU, GPU and network rows:** usage and temperature (or download and upload) beside each label, over a rolling sparkline.
- **Warnings:** usage at or above 90% turns a ring or sparkline to the warning colour; a temperature at or above 90°C turns its value to the warning colour.

- **CLI helper:** `system-metrics-collector {once|daemon}`.
- **Controls:** Pin overlays the card above apps; Auto-Hide slides it into the left display edge with the shared vertical accent handle. Both preferences persist in `~/.local/state/omarchy/system-metrics/settings.json`.
- **Blur:** `~/.local/state/omarchy/toggles/hypr/widget-glass-system-metrics.lua` for the `omarchy-system-metrics-hud` layer.
- **Toggle visibility:** `omarchy-shell shell toggle priyesh.system-metrics`.
- **Install or re-enable:** `./install-system-metrics.sh` — installs the pinned checkout, writes the blur rule and enables the plugin in Omarchy shell.
- **Disable:** `./install-system-metrics.sh --disable` — disables the plugin, hides the HUD and removes its blur rule.
- **Remove:** `./install-system-metrics.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/system-metrics-remove-<timestamp>/`, then disables and removes the plugin.

**Monitor configuration:** `~/.config/omarchy/system-metrics.json` contains `targetScreen`; the standalone installer and managed monitor policy create/update it for `widgetTargets`. Connect the configured widget display when installing/re-enabling. A pin update restarts the shell once to clear cached QML; unchanged installation does not restart. Configuration changes reload without a shell restart. If the selected display is absent, the existing second-screen/first-screen fallback applies. Removal backs up this file along with existing state. Screen-selection tests in the plugin repository run with `node tests/screen-target.test.cjs`. For updates, review and test changes in the separate repository, publish them, then update this setup’s exact pin and documentation; do not follow a branch tip.

## Weather Widget

- **Plugin ID:** `priyesh.weather-widget`
- **Type:** Original plugin, maintained in its own repository.
- **Original upstream URL:** Not applicable; this is the original plugin repository.
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-weather-widget.git`
- **Pinned commit:** `eed5061d9575634df94d3a0748135eab5883bef7`
- **Local modifications:** None.

### Behavior and controls

A glass weather card in the left column of the [side-monitor widget grid](#side-monitor-widget-grid) on the `side_right` display, between the photo frame and System (see [Glass desktop widgets](#glass-desktop-widgets)). Displays:

- **Header:** the place, then the condition, humidity (󰖎) and wind (󰖝) on one line.
- **Now:** the temperature large beside a Material weather glyph for the condition (clear, partly cloudy, cloudy, fog, rain, snow, thunderstorm).
- **Next:** three tiles for the readings three, six and nine hours ahead.
- **Honest failures:** a failed check keeps the last real reading, marked "last known", or shows "Weather unavailable" when there is none. It never shows invented weather.

- **Target screen:** `targetScreen` in the configuration below names the output and applies live; the monitor layout installer sets it. If that output is absent, the second screen, then the first, is used.
- **Configuration:** `~/.config/omarchy/weather-widget.json`. Respects Omarchy's location settings in `~/.local/state/omarchy/settings/weather.json` or auto-detects city coordinates via Open-Meteo API.
- **CLI helper:** `weather-widget {refresh|status|config}`.
- **Controls:** Header Auto-Hide (`󰘖` / `󱊒`) and Pin (`󰐃` / `󰤱`) buttons slide the card into the left edge or move it above applications; settings persist in `~/.local/state/omarchy/weather-widget/settings.json`. The collapsed card leaves the same edge target and vertical accent handle as the task widget. Its position is fixed by the grid; the legacy `position` and `topMargin` keys in its configuration are ignored.
- **Blur:** `~/.local/state/omarchy/toggles/hypr/widget-glass-weather-widget.lua` for the `omarchy-weather-widget` layer.
- **Toggle visibility:** `omarchy-shell shell toggle priyesh.weather-widget`.
- **Install or re-enable:** `./install-weather-widget.sh` — installs the pinned checkout, writes the blur rule and enables the plugin in Omarchy shell.
- **Disable:** `./install-weather-widget.sh --disable` — disables the plugin, hides the HUD and removes its blur rule.
- **Remove:** `./install-weather-widget.sh --remove` — archives configuration and state under `~/.local/state/arch-setups/backups/weather-widget-remove-<timestamp>/`, then disables and removes the plugin.

## Immich Photo Frame

- **Plugin ID:** `priyesh.immich-photo-frame`
- **Type:** Original private plugin, maintained in its own repository.
- **Original upstream URL:** Not applicable; this is the original plugin repository.
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-immich-photo-frame.git` (private)
- **Pinned commit:** `b8c29fc0abc9b4987fb9ec752176629d52a450b4`
- **Local modifications:** None.

### Behavior and controls

Provides a desktop-only Polaroid-style photo frame heading the left column of the [side-monitor widget grid](#side-monitor-widget-grid) on `DP-4`, centred on the card column with its tape level with the right column's top. It is modeled after the supplied framed-photo reference. The photo fills a cropped image well inside a lightly tilted paper frame, has a theme-aware paper/tape/shadow treatment, and keeps the decorative layer behind application windows. Its caption prints the capture date followed by the photo's saved city, region, and country.

- **Source:** Follows every page of the configured Immich metadata-search API and selects uniformly from all non-archived images, rather than sampling only the API's first result page or favoring geotagged photos. A persistent shuffle-cycle history guarantees every currently available image is selected once in random order before any repeats; a new cycle cannot immediately repeat the current image. It downloads only the selected asset's preview thumbnail and never stores the API key, originals, or library metadata in this repository.
- **Rotation:** Selects a photo at shell startup, then hourly. Click the frame to select another photo from the same no-repeat random cycle immediately.
- **Configuration:** `~/.config/omarchy/immich-photo-frame.json`, mode `0600`. It contains the Immich base URL, API key, and target output. The source key is local-only and is backed up only as part of this feature's explicit removal archive.
- **Cached state:** `~/.local/state/omarchy/immich-photo-frame/` holds the current preview, minimal display state, and `selection-history.json` containing only asset IDs used by the no-repeat cycle, all with mode `0600`.
- **CLI helper:** `immich-photo-frame {refresh|status}`.
- **Controls:** Click the photo or run `immich-photo-frame refresh` to fetch a new image. The shared round glass Auto-Hide (`󰘖` / `󱊒`) and Pin (`󰐃` / `󰤱`) buttons sit in its top-right photo corner on a solid pill, readable over bright photos. Collapsing slides the frame into the left edge, leaving a glass edge rail and the shared vertical accent handle; the frame stays revealed while the pointer is over any part of it, including the photo and controls, and collapses after the pointer leaves. Preferences persist in `~/.local/state/omarchy/immich-photo-frame/settings.json`. Disable or re-enable with its installer.
- **Blur:** `~/.local/state/omarchy/toggles/hypr/widget-glass-immich-photo-frame.lua` for the `immich-photo-frame` layer (it frosts only the collapsed edge rail; the paper is opaque).
- **Install or re-enable:** `./install-immich-photo-frame.sh` installs the exact pinned private checkout, writes the blur rule and enables the widget. A changed pin restarts the shell once so the new QML loads.
- **Disable:** `./install-immich-photo-frame.sh --disable` disables only the frame and removes its blur rule.
- **Remove:** `./install-immich-photo-frame.sh --remove` archives the local configuration and cache under `~/.local/state/arch-setups/backups/immich-photo-frame-remove-<timestamp>/`, then disables and removes the plugin.

## Obsidian Tasks Widget

- **Plugin ID:** `priyesh.obsidian-tasks`
- **Type:** Original private plugin, maintained in its own repository.
- **Original upstream URL:** Not applicable; this is the original plugin repository.
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-obsidian-tasks.git` (private)
- **Pinned commit:** `befc99e1b38753fabbeb321818f514fade330e03`
- **Local modifications:** None.

### Behavior and controls

Provides a desktop list of the active tasks represented by `00 Home/Tasks.md`, anchored to the bottom-left of its target output (the `side_left` display, DP-5 today; the plugin's own default is DP-6). It is a glass card (see [Glass desktop widgets](#glass-desktop-widgets)) with the grid's 16px edge and bottom gutter that grows with its tasks up to the window height and scrolls past that. Clicking a task opens the note it lives in; the header's open button opens the dashboard. Links are built by the helper and checked against `obsidian://open?vault=…&file=…` before they are opened.

- **Header:** open and due counts, then open-dashboard, Auto-Hide and Pin buttons.
- **Area filters:** chips for **All** and each area that has open tasks (Inbox, Personal, Projects, Homelab, Work), each with its count. They wrap onto a second line rather than overflowing.
- **Rows:** a priority dot, a title that wraps to two lines, and a due label (Overdue, Today, Tmrw or a date) or else the task's area.
- **On-Top Pin Control (`󰐃` / `󰤱`):** Switches the widget to `WlrLayer.Overlay` to stay visible above open applications.
- **Auto-Hide Control (`󰘖` / `󱊒`):** When enabled, automatically slides into the left screen edge with smooth easing when unhovered, leaving a vertical reveal handle; hovering the handle or card slides it back in.
- **Task scope:** Mirrors the dashboard's global `#tasks` filter: unchecked task lines whose first token is `#tasks`, from every folder except `00 Home`, `90 Archive`, and `_System` templates. It reads each source task once rather than duplicate query output, reads Tasks-plugin priority (🔺 ⏫ 🔼 🔽 ⏬), due (📅) and scheduled (⏳) dates, and sorts what is due or scheduled today or earlier first, then later dates, then priority, area and title.
- **Refresh:** Reads the vault at plugin startup and every minute; `obsidian-tasks-widget refresh` runs a manual refresh.
- **Configuration:** `~/.config/omarchy/obsidian-tasks.json` holds the vault path/name, dashboard path, and target output (default `DP-6`).
- **Cached state:** `~/.local/state/omarchy/obsidian-tasks/state.json` contains display tasks and `settings.json` saves pin/auto-hide preferences.
- **Blur:** `~/.local/state/omarchy/toggles/hypr/widget-glass-obsidian-tasks.lua` for the `obsidian-tasks-widget` layer.
- **Install or re-enable:** `./install-obsidian-tasks-widget.sh` installs the exact pinned private checkout, writes the blur rule and enables the widget. A changed pin restarts the shell once so the new QML loads.
- **Disable:** `./install-obsidian-tasks-widget.sh --disable` disables only the widget and removes its blur rule.
- **Remove:** `./install-obsidian-tasks-widget.sh --remove` archives the local configuration and state under `~/.local/state/arch-setups/backups/obsidian-tasks-remove-<timestamp>/`, then disables and removes the plugin.

## Bar Visibility Mode Controls

Top bar visibility is toggled by `Super+Shift+Space` (via `~/.config/hypr/scripts/bar-visibility-mode-toggle.sh`). It cycles through 3 modes:

1. **Always show**: The bar is pinned and reserves screen space.
2. **Auto-hide**: The bar hides when not hovered and reveals smoothly when the mouse touches the top 6px edge.
3. **Disabled**: The bar is completely hidden.

Shibumi Bar monitors `~/.local/state/omarchy/toggles/` (`bar-autohide` and `bar-off`) and reacts dynamically to mode changes.

## Home Assistant Environment and Lighting

- **Plugin ID:** `priyesh.home-assistant`; original private plugin in its own repository.
- **Original upstream:** Not applicable; original implementation.
- **Installation source:** `https://github.com/priyeshbhawsar15/omarchy-home-assistant.git` (private).
- **Pinned commit:** `fda0f0fae5cb69db6e63ef1ef1cb2fcc5ca1486c`.
- **Modifications:** None outside the maintained original source repository.

A glass room card on **DP-4**, in the right column of the [side-monitor widget grid](#side-monitor-widget-grid) 16px below AI Quota (see [Glass desktop widgets](#glass-desktop-widgets)), with two views chosen in its header:

- **Controls:** a comfort strip (room temperature, humidity, a Warm/Cool/Humid/Dry/Mild chip and outdoor HA weather), a three-column grid of device keys (Tube, Top 1, Top 2, Fan, AC and Mood), and a labelled "Scenes" row of 48px buttons, two per row (Mood Lighting, Focus Mode), each with an icon disk and the full scene name. A key fills with colour while on (Mood with the strips' own colour), shows a status disk while its call is pending (… then ✓ or ✕), and opens its sheet on right-click or a 450ms hold.
- **3D room:** the same card with a Qt Quick 3D model of the room above the comfort strip, built from the Bedroom face in the kit's reference listing. Lights, fan, AC and the Monitor/Bed/Window WLED strips follow live state: strip colour and level, a spinning fan, a swinging AC flap, ceiling and tube glow. Drag to turn and tilt, scroll to zoom, click a device to toggle it, right-click a strip to open Mood; walls facing the camera fade out. Without `qt6-quick3d` this view shows a notice and the controls view still works.
- **AC sheet:** setpoint dial with ± buttons, power, mode, fan and airflow chips, and preset and sideways-swing menus, all from the entity's own supported values. Dial drag commits on release; ± and arrow keys step within its limits.
- **Mood sheet:** all strips or one at a time, power, brightness, hue, eight swatches and the entity's actual effect list.

Device actions run one at a time in order; a newer value for the same entity and command replaces one still waiting. The chosen view persists in `~/.local/state/omarchy/home-assistant/view.json`. IPC: `omarchy-shell priyesh.home-assistant setView controls|room` and `openSheet ac|mood|""`. Escape closes an open sheet, then hides the card. No bar entry, new global shortcut or smart-home automation is created.

**Removed controls:** Good Night and Leave Home have been removed from default and current local configuration, and are filtered from legacy scene mappings. Mood Lighting and Focus Mode remain. **Intentional limitation:** Monitor (`light.window`) is unavailable in HA; no direct WLED bypass is used. Repair its HA integration separately; no substitute device actions are invented.

- **Configuration:** `~/.config/omarchy/home-assistant.json`, seeded only if absent, holds `baseUrl`, `tokenFile`, output/top margin and entity mappings. New setup seeds a blank URL and empty entity choices before the backend runs, avoiding its historical personal defaults. Local `--settings` supports those fields and climate/sensor/weather/switch/scene/light mappings; optional `roomName` titles the card and an optional `room` object maps a 3D role (`top1`, `top2`, `tube`, `fan`, `bed`, `desk`, `window`) to an entity when name matching is not enough; the token remains a file reference, not an inline secret. `targetScreen: "DP-4"`, `topMargin: null` places it at y 703 in the widget grid, 16px below AI Quota; a numeric margin remains an explicit override. The existing local configuration was backed up before moving it from DP-6. Re-enable after changing mappings. Personal configuration is local-only.
- **Credentials:** existing `~/.config/omarchy/hass/token`, mode `0600`. Python reads it without putting the token into QML, process arguments, logs or cached state. HTTPS certificates are verified and redirects rejected. The token is never published or removed by this installer.
- **Transport:** REST states and domain/service calls plus authenticated WebSocket state-change events with reconnect. Stale/offline readings remain labelled disconnected and controls disabled. Actions are not replayed after connection loss. Only configured entities and supported values can be submitted.
- **Controls:** persistent Pin (`󰐃` / `󰤱`) selects Overlay versus default Bottom; Auto-Hide (`󰘖` / `󱊒`) defaults on and is enabled for this deployment; it hides/reveals the full card instantly at the right edge using the 14px mask, 6×80px accent handle and 700ms departure delay. The standard slide/fade animation is deliberately omitted per this user's explicit request. An open sheet holds the card revealed. Preferences and selected telemetry reside in `~/.local/state/omarchy/home-assistant/` (user-only files). Aether tokens theme the controls dynamically. Screen-keyed Variants show nothing when DP-4 is absent, rather than falling back onto excluded outputs.
- **Dashboard:** launches the existing `~/.local/share/applications/Home Assistant.desktop` through `gio launch`; that webapp must exist on a fresh machine.
- **Blur:** `~/.local/state/omarchy/toggles/hypr/widget-glass-home-assistant.lua` for the `omarchy-home-assistant` layer.
- **Dependencies:** Omarchy/Quickshell, `qt6-quick3d` (installed by the installer with `omarchy pkg add` for the 3D room), Python 3 with venv/pip, Git, jq, gio, private GitHub repository access and a dedicated HA long-lived token. A user-local venv pins `websocket-client==1.8.0`; no HA configuration is modified. Regenerating the room meshes (`tools/extract_room.py` in the plugin repository) additionally needs `assimp` at build time only. Other room-control software can independently change devices, so readings remain authoritative from HA.
- **Install/re-enable:** `./install-home-assistant.sh`; registered in `install-all.sh`. Changed pins restart the shell once to avoid cached QML. Matching current installations print `already installed` and exit 0.
- **Disable:** `./install-home-assistant.sh --disable`; stops transport, removes only this widget's windows and removes its blur rule. `qt6-quick3d` stays installed. The installer additionally uses a transport PID/source record and verifies `/proc` command identity before signalling it, preventing a stale reload generation from retaining the HA reader; unrelated processes are never targeted.
- **Remove:** `./install-home-assistant.sh --remove`; archives config/state under `~/.local/state/arch-setups/backups/home-assistant-remove-<timestamp>/`, then removes the clean managed checkout. Preserves the pre-existing HA token and user-local runtime. No shortcuts/menu entries require cleanup.
- **Update:** review/test in the separate original repository, publish authorized changes, then advance the installer pin and both documentation entries together. Do not use branch-tip `omarchy plugin update`.

**Verification (glass redesign, 2026-12-19):** 13 backend tests (adding the persisted view command and a check that every room mesh and texture is shipped) and manifest validation passed. In the live shell on DP-4 with `qt6-quick3d` 6.12.1, the controls view, 3D room view, AC sheet and Mood sheet rendered with blur and no widget errors in the shell log, the room showed live strip colours, and its ceiling glow followed a real light change. The room's device hot-spots were checked in a standalone window, where pointer motion reached its hover handler. Not yet accepted by hand: clicking devices in the room, its hover label and hint (Hyprland's cursor warp sends no pointer motion, so they were not driven live), and every device-changing call from the new keys and sheets; no device-changing service calls were issued. Earlier revisions' results are in the plugin's `TESTING.md`.

## Home Assistant screen control (scripts, not a shell plugin)

Three lock modes that Home Assistant can trigger on this PC. They are commands, not a shell plugin: no plugin ID, bar widget, menu entry or keyboard shortcut. They rely on the [Lock Screen Explorer](#lock-screen-explorer) fork's `setPowerMode` IPC and its `phasedPower` main/side groups (main `DP-6`; sides `DP-5`/`DP-4`, from `lockMain`/`lockSides` in the monitor policy).

| Command | Not locked | Already locked |
|---|---|---|
| `ha-screen lock` (`ha-screen-lock`) | Locks with the normal behaviour: main off after its timeout (60 s), sides after theirs (300 s) | Relights every monitor and restarts those countdowns |
| `ha-screen off` (`ha-screen-off`) | Locks and turns every monitor off: the main powers off and the Lenovos are disabled (see below) | Turns every monitor off |
| `ha-screen sides` (`ha-screen-sides`) | Locks, turns the main monitor off, keeps the sides lit | Lights the sides and keeps them on; the main stays off |

What "dark" means for the Lenovos follows Lock Explorer's settings: with `disableMonitors` (the managed setting) they are disabled outright, so they really switch off, and `sides` brings them back without lighting the main; with `keepLinkMonitors` they would stay powered under the full black overlay. Neither uses plain DPMS-off, which makes their DP→HDMI links drop. A mode lasts until unlock, then the next lock starts in the normal behaviour again. Input (Hyprland wakes displays on key press and mouse movement) still wakes every monitor and restarts the countdowns, but under the mode's tints: after `off` everything goes dark again on the timeouts, and after `sides` only the main does. Running `ha-screen lock` while locked switches back to the normal behaviour. Your saved timeouts and tints in Lock Explorer settings are never changed.

**Home Assistant side.** The scripts run as the desktop user over SSH; `authorized_keys` already holds a key labelled `home-assistant-gaming-pc`. Example `configuration.yaml`, with the key at `/config/.ssh/id_ed25519` and `<pc>` set to this machine's LAN or Tailscale name:

```yaml
shell_command:
  pc_screen_lock: ssh -i /config/.ssh/id_ed25519 -o StrictHostKeyChecking=accept-new priyesh@<pc> .local/bin/ha-screen lock
  pc_screen_off: ssh -i /config/.ssh/id_ed25519 -o StrictHostKeyChecking=accept-new priyesh@<pc> .local/bin/ha-screen off
  pc_screen_sides: ssh -i /config/.ssh/id_ed25519 -o StrictHostKeyChecking=accept-new priyesh@<pc> .local/bin/ha-screen sides
```

Call them from automations with `action: shell_command.pc_screen_off` and so on. Each prints one line (for example `ha-screen: locked (off)`) and exits 1 with a reason on stderr if the desktop session, the lock IPC or the lock itself is unavailable. A desktop session must be logged in; the script takes the Hyprland and Omarchy variables, and a UTF-8 locale when the SSH login has none, from UWSM's user environment. (Before 2026-12-14 a missing `LANG` made every Home Assistant call fail with `the screen did not lock`: Qt's locale warning on stdout broke the lock-state JSON, so the PC locked but the mode was never set.) Restricting that SSH key to these commands (`command=`/`restrict` in `authorized_keys`) is optional and not done by this setup, because the same key may serve other automations.

- **Dependencies:** `install-lock-explorer.sh` at pin `2a72f0e6051760d8dd42f4852e7d5ff5197cea9c` or later with `phasedPower` configured, `jq`, `flock`, systemd user session (UWSM), and `sshd` reachable from Home Assistant. With an older Lock Explorer the script exits with a message to rerun its installer.
- **Conflicts:** other display-power daemons, as for Lock Explorer. A Lock Explorer settings change while locked restarts the countdowns under the active mode.
- **Install/update:** `./install-ha-screen-control.sh`; registered in `install-all.sh` after Lock Explorer. Prints `already installed` when current.
- **Disable/remove:** `./install-ha-screen-control.sh --disable` (or `--remove`) deletes `~/.local/bin/ha-screen` and its three links after backing up the script under `~/.local/state/arch-setups/backups/`. Home Assistant automations calling it will then fail; remove them in Home Assistant. Lock Explorer and its settings are unaffected.
- **Verification:** 16 stub-command tests, run without a locale as over SSH, cover each mode locked and unlocked, locale import and fallback, warning noise before replies, the alias names, environment import for SSH, an old Lock Explorer, a failed lock, and the installer's idempotence, backup and refusal to touch unmanaged files. A live run on the real displays (each mode from unlocked and from locked, then input and unlock) is still pending.

## T3 Planner-Executor Workflow Adapter

Optional: not selected by the safe profile. Provider/model names below describe the personal seed, not a universal requirement. `--planner-config FILE` on `install-all.sh` or `T3_PLANNER_EXECUTOR_SEED_CONFIG` on a direct invocation selects another validated seed. Existing explicit runtime values win; preflight derives the required executor from the current config/seed (Codex may be provisioned by its selected installer). Native Antigravity execution requires its genuine binary pair. Authentication, selected-model availability and real dispatch/review behavior remain explicit acceptance checks.

- **Feature ID:** `t3-planner-executor`.
- **Type:** Separately maintained orchestration adapter package for T3 Code.
- **Original upstream and installation source:** `git@github.com:priyeshbhawsar15/t3-planner-executor.git` (private GitHub repository).
- **Pinned release:** `7ab9c0dd9774a75ee814a49ef41b281a03e96c36` (published and verified private release; explicit `--pin PENDING_PUBLICATION` remains rejected by the installer).
- **Local modifications:** None copied into `arch-setups`. The separate repository houses the runtime package; this repository manages personal configuration seeding, lifecycle scripts, and T3 integration.

### Behavior and controls

Connects T3 Code to an automated Planner -> Executor -> Planner Review workflow loop, providing transparent multi-model dispatch across Pi, Codex, Claude, and native Antigravity. Wrappers intercept provider requests to enforce shell execution policies and multi-round iterative review. By default, fresh configurations seed the **hybrid workflow** (`planner.allowEdits: true` and `shellPolicy: 'planner-workspace'`), allowing the root Planner turn to directly handle localized low-complexity edits (a few lines, small config/doc/test updates, routine working-tree merges and conflict resolutions) and run verification checks, while delegating substantial, multicomponent, parallel, or explicitly requested work (`executor=<provider>`) to child Executor threads. Comprehensive operational documentation is maintained in the package guide at [`WORKFLOW.md`](https://github.com/priyeshbhawsar15/t3-planner-executor/blob/main/WORKFLOW.md) (also available locally at sibling `../t3-planner-executor/WORKFLOW.md`). State file transactions are synchronized using Linux `util-linux` (`flock`) advisory locks alongside unique atomic temporary files (`<statefile>.<pid>.<uuid>.tmp`) during mutations to protect concurrent ledger updates. The lock helper uses a verified standalone Node.js runtime discovered on PATH (or set with `T3_STATE_NODE_BINARY`), rather than assuming compiled Pi can evaluate JavaScript through `process.execPath`. Runtime verification shares the acquisition deadline; helper startup failures are distinguished from actual lock contention. Fully quit and reopen T3 Code when idle after an update so existing provider processes load the corrected module.

- **Personal Configuration:** Managed runtime configuration resides at `~/.config/t3code/planner-executor/config.json`, seeded only for missing keys from `t3/planner-executor.json`:
  - `enabled`: `true`
  - `planner`: provider `inherit`, model `inherit`, thinking `inherit`, `allowEdits`: `true`
  - `executor`: provider `pi`, model `antigravity/gemini-3.8-flash`, thinking `high`
  - `providerDefaults`:
    - `pi`: model `antigravity/gemini-3.8-flash`, thinking `high`
    - `codex`: model `gpt-6-luna`, thinking `high`, serviceTier `default`
    - `claudeAgent`: model `null`, thinking `null`
    - `antigravity`: model `gemini-3.8-flash-low`, thinking `null`
  - `maxFixRounds`: 2
  - `shellPolicy`: `planner-workspace`
  Existing explicit operator values are preserved on install and update. Missing keys receive seed defaults; an older config without `allowEdits` may acquire `true` while retaining its shell policy. Check both controls when updating. To switch an explicitly strict configuration to hybrid, set `allowEdits: true` and `planner-workspace`. Strict mode (`allowEdits: false`, `read-and-test-allowlist`) remains supported.

### Dependencies, conflicts, and lifecycle

- **Prerequisites:** Node.js, Git, Python 3, Linux `util-linux` (`flock` for cross-process state file transaction locks), and a mise-managed executor CLI (`pi` configured by default, `codex`, `gh`).
- **Native Antigravity:** Discovers `agy_acp_server.par` and `localharness_external` from active managed tools under `~/.t3/tools/antigravity-acp/<platform>-<arch>/active.json` or existing descriptors; reports pending status with rerun instructions without fabricating binaries or marking the adapter activated if not configured.
- **Install or verify:** `./install-t3-planner-executor.sh` (registered in `install-all.sh` immediately after `install-t3code.sh`). Checks exact pinned revision, byte-for-byte runtime files, executable modes, symlinks, valid JSON shape, exact Pi extension arguments in `settings.json`, and native Antigravity descriptors. Matching state prints `already installed` and exits 0.
- **Enable:** `./install-t3-planner-executor.sh --enable` persists the enabled choice and sets `enabled: true`. Fails closed preserving state if config or dependencies are invalid.
- **Disable:** `./install-t3-planner-executor.sh --disable` sets `enabled: false` and remembers the choice across `install-all.sh`. Fails closed without profile changes if config is malformed.
- **Remove:** `./install-t3-planner-executor.sh --remove` preflights settings, unconfigures all managed T3 provider instances and aliases (restoring verified backend paths), removes the launcher symlink, archives all managed runtime files, settings, and descriptors under `~/.local/state/arch-setups/backups/t3-planner-executor-remove-<timestamp>/`, and unlinks only owned adapter files while preserving custom manual files, local workflow state, and personal config. Refuses deletion if backend paths cannot be verified. Historical backups, vendor binaries (`~/.t3/tools`), and authentication remain untouched.
- **Conflicts:** None; preserves Codex mise protocol-safe launcher and other Pi extensions.

## Removed integrations

The `per-monitor-bar` plugin remains removed. Its installer, source checkout, visibility-mode shortcut, and local state were archived during the plugin reset. Omarchy's default `Super+Shift+Space` bar toggle remains in use.

## Adding future plugins

Plugins can implement an original requested feature or come from a community repository supplied by the user. Keep each feature independently toggleable. Original plugins live in separate repositories; community plugins use upstream directly unless source modifications require a separate fork. Prefer supported configuration over code changes.

The agent handles repository/fork creation and maintenance when requested and authorized; the user need not create each repository manually. GitHub CLI/API authentication is required for repository and fork creation; SSH alone covers Git operations. Confirm any unclear account, repository name, visibility, or publishing authorization first.

For each plugin:

1. Review its source, installation hooks, dependencies, and compatibility before execution.
2. Record the original upstream URL (if applicable), installation source URL, exact pinned commit, and any modifications here. Keep source in upstream, a dedicated fork, or the original plugin's own repository—not copied into this setup repository. Preserve licenses and attribution. Use submodules only if explicitly requested.
3. Add an idempotent installer to `install-all.sh`, using supported Omarchy commands where available, and document it in `SCRIPTS.md`. Install the pinned commit, not the latest branch tip. Check both revision and managed configuration before treating an existing installation as current.
4. Record its purpose, behavior, dependencies, conflicts, configuration, keyboard shortcuts, and installation/update/removal procedure here.
5. Document and test independent enable/disable behavior, including cleanup of plugin-owned shortcuts and menu entries. Standard shell plugins use `omarchy plugin enable <id>`, `omarchy plugin disable <id>`, and `omarchy plugin remove <id>`; document any additional steps required by that plugin.
6. For updates, integrate upstream changes into the fork if needed, resolve conflicts, and test before publishing authorized changes and advancing this repository's pin. Keep installed configuration and both documentation files synchronized. Offer useful fixes upstream with user authorization, and consider dropping a fork once upstream provides the needed behavior.

Maintenance happens on request. Automatic monitoring or scheduled updates require separately configured and authorized automation.

## Sunshine remote streaming (application, not a shell plugin)

Sunshine streams the logged-in desktop, audio and remote input to paired Moonlight clients over the LAN or Tailscale. Installed from the Omarchy package repository; upstream is https://github.com/LizardByte/Sunshine. This is package-managed software, with no plugin fork, copied source or plugin commit pin. The repository owns only its installer, network policy and service launcher.

Run `./install-sunshine.sh`, then create the admin login on this PC at `https://localhost:47990` and restart Sunshine; until a login exists the admin page only opens on this PC, and afterwards it accepts private LAN and Tailscale sources. The single entrypoint includes it when selected in a profile; Tailscale is a separate optional application. See [setup and connection steps](sunshine/README.md). No new keyboard shortcuts, menu entries or shell plugin dependencies. Existing monitor/encoder selection and credentials are preserved; old network settings are privately backed up. Administration and streaming bind all IPv4 interfaces (`0.0.0.0`) so LAN and Tailscale work together, including after an interface reconnects. Startup does not call or require Tailscale or a LAN address. UPnP is disabled, stream encryption required, and only exact current host IPv4 origins are trusted for browser administration; other origins retain native CSRF checks. Restart Sunshine to refresh remote UI origins if an address appears later; native streaming needs no restart. Connect to the LAN IP locally or Tailscale IPv4 remotely. Access follows the host firewall, Tailscale policies for tailnet traffic, and Sunshine pairing/admin credentials. No router forwarding or firewall changes are applied.

If Moonlight reports “client is not verified” and the host logs “Client certificate identity is not enabled”, check for duplicate certificate identities left by repeated pairing. This Sunshine version rejects multiple records for the same certificate. `./install-sunshine.sh --repair-pairing` makes a private backup, retains the newest enabled record per identical certificate and preserves unrelated clients/credentials; disabled duplicate records require explicit review. This is an opt-in state repair, not a plugin/source modification or a certificate-verification bypass. Avoid pairing again when the phone already has a valid host entry. For an explicit fresh start, `./install-sunshine.sh --reset-pairing` archives then removes all Sunshine client trust and the host certificate/key, retaining the admin login. All clients must forget the old PC and pair once against the regenerated identity; this does not change Tailscale certificates.

While the main host streams, the monitors listed in the monitor policy's `sunshineStream.landscape` (on the desk: the left Lenovo) turn landscape, because portrait monitors reach the stream sideways. Optional `sunshineStream.mirror` monitors (the right Lenovo) show the same picture and `sunshineStream.off` monitors (the OLED) turn off. The normal layout returns when the app is quit, or two minutes after the client disconnects; a quicker reconnect keeps landscape. If an app is still running when those two minutes end, Sunshine is restarted so the next connection starts fresh in landscape; a resumed session would keep the portrait mouse mapping. Sunshine streams the `sunshineStream.capture` monitor, found by its serial number. While the stream runs, that monitor gets focus, and **Super + 1–0**, **Super + Shift + 1–0** and **Super + Shift + Alt + 1–0** switch or move to that monitor's workspaces whichever monitor has focus, so they never change a monitor the client cannot see; Omarchy's own bindings return when the stream ends. This needs no new shortcut, is part of the Sunshine installer, and is off on hosts without `sunshineStream`. See [landscape while streaming](sunshine/README.md#landscape-side-monitors-while-streaming).

Enable with `./install-sunshine.sh --enable`; disable with `./install-sunshine.sh --disable`, which also stops the watcher and restores the layout. Updates use the normal Omarchy package workflow; rerun the installer afterward to reconcile settings. Removal: disable the service, privately back up `~/.config/sunshine`, remove only `~/.local/bin/sunshine-host`, `~/.local/lib/arch-setups/sunshine-stream-display.py` and `.json`, `~/.config/systemd/user/arch-sunshine-stream-display.service` and `~/.config/systemd/user/app-dev.lizardbyte.app.Sunshine.service.d/arch-setups-network.conf`, delete the `global_prep_cmd` line from `sunshine.conf`, run `systemctl --user daemon-reload`, and remove the Sunshine package through Omarchy if desired. Preserve credentials unless deliberately resetting pairings; Tailscale is independent and remains installed. Disable/remove the installer selection in your profile/local choices to prevent future reinstall.

Requires a running Hyprland session and DRM/KMS capture, a supported hardware encoder and uinput support. Managed capture uses KMS to avoid the unavailable RemoteDesktop portal on Hyprland. Package hooks manage capture capabilities and input-device rules. Sleep, login-screen access, headless display creation and resolution changes are not configured; the only automatic monitor changes are the stream layout and, on a locked PC, lighting the side monitors through Lock Explorer's `sides-awake` mode after a launch found no monitor or while a client is connected. The PC stays locked.

The separate Virtual Desktop 1080p host (`install-virtual-desktop.sh`, a second Sunshine instance with a headless `SUNSHINE-VIRTUAL-1080P` output on port base 48989) has been removed. To clean up a machine that still has it: stop and disable `arch-sunshine-virtual.service`, privately back up then remove `~/.config/sunshine-virtual`, `~/.local/lib/arch-setups/sunshine-virtual.py` and `~/.config/systemd/user/arch-sunshine-virtual.service`, run `systemctl --user daemon-reload`, delete its UFW rules (`sudo ufw --force delete allow from <10.0.0.0/8|172.16.0.0/12|192.168.0.0/16> to any app ArchSunshineVirtual`, `sudo ufw --force delete allow in on tailscale0 to any app ArchSunshineVirtual`) and then `/etc/ufw/applications.d/arch-sunshine-virtual`, and drop `install-virtual-desktop.sh` from `~/.local/state/arch-setups/features.json`. Forget its PC entry in Moonlight. Other Sunshine autostarts must be disabled to avoid duplicate listeners.

## SDDM automatic login with startup lock (system integration)

Opt-in companion behavior for unattended remote access: SDDM logs the selected
current user into the UWSM Hyprland session, then a dedicated user service requests
and verifies the existing Omarchy lock. This is not a shell plugin and has no
upstream fork, plugin pin, copied plugin source or new shortcuts. It uses the
native lock IPC, retaining the active lock screen and dynamic theme. Built-in
lock functionality remains package-managed; Lock Explorer remains independent.

Enable with `./install-sddm-autologin.sh --enable`, inspect with `--status`, and
disable with `--disable`. The root drop-in and user startup-lock unit are managed
together; disabling removes neither normal password login nor regular locking.
`Relogin=false` leaves the greeter visible after intentional logout. No display
manager restart or reboot is performed. Requires SDDM, UWSM Hyprland and working
Omarchy password-lock IPC; no dependency on Sunshine or a particular lock plugin.
Disabled by default in both shipped profiles; successful direct choices are
remembered by the single-script setup. Existing conflicting startup lockers
should be disabled separately rather than running two session lockers.

The startup guard waits for a secure session lock, and requests UWSM shutdown
if locking fails. Automatic login still exposes a startup interval before the
lock initializes; disk encryption and encrypted keyrings remain separate. Remote
unlocking through Moonlight and next-boot behavior need a real boot/client test.
See [configuration, updates, backups and removal](sddm/README.md). Updates are
applied by rerunning the selected installer; disabling never changes unrelated
plugins, idle/suspend locking, greeter theme, PAM or personal Hyprland modules.

## Fluentbird Thunderbird theme (application theme, not a shell plugin)

Gives Thunderbird's mail UI a Windows 11 Fluent look (rounded cards, Fluent icons, spaces rail and a tab strip), following the system light/dark preference. It is a `userChrome.css` theme for an application, not an Omarchy shell plugin, so it has no plugin ID, `omarchy plugin` entry, bar widget, menu entry or keyboard shortcut. Thunderbird itself comes from the Omarchy package repository.

| | |
|---|---|
| Upstream | https://github.com/Deathbyteacup/fluentbird (Danny King; MIT licence, Fluent icons © Microsoft, MIT) |
| Installation source | The same upstream URL. No fork and no copied source in this repository. |
| Exact commit | `aec46b35aebde03c0da5575fa54692c3eac09585` (upstream `main`, README release 1.1.4), also recorded in `config/plugin-sources.json` |
| Local modifications | None to upstream files. Personal CSS lives in `thunderbird/fluentbird-custom.css` and is deployed as `chrome/custom.css`, replacing upstream's empty stub. The upstream licence is deployed as `chrome/LICENSE.fluentbird`. |

Review before pinning: pure CSS plus SVG/PNG assets, no scripts, installation hooks, remote `url()` or `@import` (the only import is the local `custom.css`).

### Behavior and configuration

- `./install-fluentbird.sh` (selected in the safe `features.json` default and the personal profile, after `install-thunderbird.sh`) checks out the pinned commit and copies the theme into the `chrome/` folder of the profile Thunderbird starts with, then adds a marked block to that profile's `user.js` setting `toolkit.legacyUserProfileCustomizations.stylesheets` to `true`. Restart Thunderbird to apply.
- Dark/light follows the system (`prefers-color-scheme`; this desktop prefers dark). The theme's Windows-only Mica preferences (`widget.windows.mica*`) are not set because they do nothing on Linux. Without Mica, the stock theme lets the desktop wallpaper show through (Thunderbird's body paints no background, the theme makes the left rail transparent and fades all content to 90%), so `thunderbird/fluentbird-custom.css` restores a solid window. Omarchy's desktop-wide window opacity (98.5% active, 96% inactive) still applies, as for every other application.
- `thunderbird/fluentbird-custom.css` also starts the left rail below the header, anchored to the header's bottom edge so it follows the tab bar appearing and disappearing. The header then spans the full window width. If Thunderbird ever drops CSS anchor positioning, the rail falls back to its stock full-height position. Recheck these overrides after Thunderbird updates or a pin change.
- Put further personal CSS in that file and rerun the installer. Upstream imports it at the top of `userChrome.css`, so it loses source-order ties and most upstream rules use `!important`: an override needs `!important` plus a more specific selector (for example prefixed with `:root`).
- Upstream's own limits apply: compose and pop-up windows, the Settings pages and parts of Calendar/Tasks/Chat live in shadow DOM and cannot be themed; upstream does not test Linux.
- Fresh installs: Thunderbird creates its profile on first launch. Until then the installer exits `0` with a notice and `doctor.sh --acceptance` reports the theme **pending** (exit 2). Start Thunderbird once, then rerun `./install-fluentbird.sh`.
- Only the installation's default profile is themed. Select another one with `ARCH_SETUPS_THUNDERBIRD_PROFILE=DIR`.

### Dependencies and conflicts

- Requires Thunderbird (`install-thunderbird.sh`), Git and Python 3.
- Thunderbird's **System** theme must stay selected (Settings > General > Appearance). Choosing Light, Dark or an add-on theme disables the look; the installer and doctor warn but never change this preference.
- It never overwrites files it does not own. An existing different `chrome/userChrome.css`, `custom.css`, `Icons/` or `Titlebar_Icons/` file, or a symlinked `chrome/` or `user.js`, stops the installer with a list of the conflicting paths and changes nothing. Move them aside, or fold them into `thunderbird/fluentbird-custom.css`, and rerun.

### Install, enable, disable, update and remove

- Install/enable: `./install-fluentbird.sh` (or `--enable`). Inspect with `./install-fluentbird.sh --status` or `./doctor.sh`.
- Disable: `./install-fluentbird.sh --disable` removes the deployed theme files and the managed `user.js` block, keeps the checkout, and is remembered so full setup skips it. Re-enable by running the installer again. Thunderbird's other preferences, accounts and mail are unaffected, and Thunderbird may keep the harmless stylesheet preference in its own `prefs.js`.
- Remove: `./install-fluentbird.sh --remove` does the same and also deletes the managed checkout (only when it is clean and has the expected origin). Locally edited theme files and a changed `user.js` are backed up first under `${XDG_STATE_HOME:-~/.local/state}/arch-setups/backups/fluentbird-*`. Uninstalling Thunderbird itself is a normal Omarchy package removal.
- Update: on request only, review upstream's changes, change the pin in `install-fluentbird.sh` and `config/plugin-sources.json`, update this section and rerun the installer. Nothing monitors or updates the pin automatically. If a source change is ever needed, maintain it in a separate fork that preserves the licence and attribution.
