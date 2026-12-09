# Spanned wallpapers on Omarchy's built-in engine (OWE fork)

Status: draft for approval, 2026-12-09.

## Intent

Replace `linux-wallpaperengine` with Omarchy's own wallpaper engine, OWE
(`owe`, github.com/omacom/owe), while keeping the desk layout the user
already has:

- **Main OLED** (`main`, DP-6 today) shows the whole wallpaper.
- **Side pair** (`side_left` + `side_right`, DP-5 + DP-4 today, both
  portrait) show one wallpaper spread across both screens as a single
  picture.
- **Lock screen** shows the same wallpaper as the unlocked desktop, spanned
  the same way, and **a video keeps playing behind the lock** (user's
  choice, 2026-12-09, over Omarchy's own still-poster lock).

Why: the user chose the built-in engine after seeing it run. Stock OWE
draws every monitor with its own centre crop, so the two portrait screens
show the same strip (seen live during a trial on 2026-11-26). The user
chose to fork OWE to add spanning, with stills included, and to keep
Wallpaper Controller as the picker.

## Goals

1. OWE fork draws **videos and stills** spanned across a configured group
   of monitors. Monitors outside a group keep OWE's normal cover crop.
2. Wallpaper Controller keeps its picker, 30-minute rotation, Aether
   theme sync, shortcuts and Gaming Mode stop, but hands wallpapers to OWE
   instead of launching `linux-wallpaperengine` or drawing its own layer.
3. Lock Explorer shows the same wallpaper as the desktop, spanned the same
   way. A video keeps moving on the lock, continuing from the desktop's
   frame through OWE's own lock feed.
4. The OWE fork contains only general features, each small enough to offer
   upstream on its own. Everything specific to this desk (monitor names,
   packaging, installer, Wallpaper Controller and Lock Explorer changes)
   lives in this repository or in those plugins' own repositories.
5. A fresh install reproduces all of it through `./install-all.sh`.

## Non-goals

- Wallpaper Engine **scenes and web** items. They need `linux-wallpaperengine`
  and are dropped, as the user accepted (86 scenes + 1 web of 97 items).
- Any change to the lock feed **protocol** or the `Owe.LockFeed` QML module
  (package `owe-lockfeed`). The stock module is used as shipped; spanning
  it is done in Lock Explorer's QML.
- Spanning theme **intro** clips. Intros keep stock behaviour.
- Making the span configurable from a UI. It comes from the host profile.

## Anti-goals

- The main monitor ever showing a cropped half, or the side pair showing two
  identical strips, while a span group is configured and both sides are on.
- `omarchy update` silently replacing the fork with stock OWE.
- A second wallpaper surface stacked over OWE (the cause of covered or black
  wallpapers).
- Lock and desktop drifting to different wallpapers (the old independent
  lock-video rotation).

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| **Fork OWE: one span canvas per group, each monitor shows its slice** | One decoder, one pause policy; a fork to keep merged (upstream ships often: 0.2.14 to 0.2.21 in three weeks) | **Chosen** |
| Stock OWE on main + a separate QML layer playing the video spanned on the sides | No fork, but two decoders to keep in sync and two pause policies | Rejected |
| Stock OWE, no span | Zero maintenance; sides show duplicate strips | Rejected after the live trial |

For stills:

| Approach | Trade-off | Outcome |
|---|---|---|
| **OWE fork draws stills itself when a span group is configured** | All span logic in one place; renderer stays loaded during stills (memory cost unmeasured); stills lose the shell's reveal animation and use OWE's fade | **Chosen** |
| Clone `omarchy.background` and add spanning in QML | Keeps shell animations, but breaks the repo rule to keep built-in plugins package-managed, and is a second fork | Rejected |
| Keep Wallpaper Controller drawing pre-cropped stills on its own layer | Already works, but two engines and a second background surface | Rejected |

Picker: **keep Wallpaper Controller** (user's choice) over Omarchy's
background switcher, to keep rotation, Aether colours from the wallpaper and
the existing shortcuts.

Lock screen:

| Approach | Trade-off | Outcome |
|---|---|---|
| **OWE lock feed (`Owe.LockFeed`), spanned in Lock Explorer's QML** | Moving lock that continues the desktop's exact frame from the same decoder, under OWE's pause rules (battery, blocklist, DPMS, sleep); uses OWE's supported lock interface; new integration code in Lock Explorer | **Chosen** (user wants a moving lock and left the method to the builder) |
| Lock Explorer's own QtMultimedia player (today's behaviour) | Already works and spans; restarts the video from its start, keeps a separate lock-video setting in sync, ignores OWE's pause rules | Rejected |
| Omarchy's lock behaviour: cached still poster, nothing plays | Matches stock Omarchy (checked 2026-12-09: its lock does not import `Owe.LockFeed`); the lock no longer moves | Rejected by the user |

## Design

### 1. OWE fork (`priyeshbhawsar15/owe`)

Fork `omacom/owe` (MIT; keep licence and attribution).

**Upstream shape.** The fork carries exactly two features, each on its own
branch cut from upstream `main`, each a self-contained change that could
be opened as its own pull request:

| Branch | Feature |
|---|---|
| `feature/span-groups` | `[span]` groups: videos and stills drawn across a group of monitors |
| `feature/audio-option` | `[render] audio`: play or drop a video wallpaper's sound track |

Rules for both:

- Off by default: with the new settings absent, behaviour is byte-for-byte
  stock. No defaults that suit this desk.
- Follow upstream's conventions: C style and comment voice of the
  surrounding code, config parsing in `src/common/config.c`, the example in
  `config/config.toml`, README sections for the new config and IPC command,
  and meson tests next to the existing ones.
- Nothing personal: no monitor names, paths, package files or installer
  code in the fork. Monitor names appear only in the user's own
  `~/.config/owe/config.toml`, written by this repo's installer.
- Smallest change that works: reuse existing paths (the textured-quad
  program, the renderer's still path, the daemon's Hyprland monitor
  query) rather than adding new subsystems.

The pinned branch `priyesh/integration` merges the two feature branches and
nothing else. Updating means rebasing each feature branch on new upstream,
then re-merging. When upstream accepts a feature, drop its branch; when
both are accepted, drop the fork and return to stock `owe`.

**Configuration (span).** New section in `~/.config/owe/config.toml`:

```toml
[span]
# Each group is drawn as one picture across its monitors. A monitor is named
# by its Hyprland connector ("DP-2") or its full description.
groups = [["DP-2", "DP-3"]]
```

The example in the fork uses generic connector names. This repo's
installer writes the desk's monitors by description, because this repo
identifies monitors by description, not port. `owe config` reports the
groups. `owe reload-config` applies changes without a restart.

**Sound.** Stock OWE plays a video wallpaper's audio track, and 7 of the 10
Workshop videos have one (`linux-wallpaperengine` ran `--silent`). The
`feature/audio-option` branch adds `[render] audio = true|false` (default
`true`, unchanged); this repo's installer writes `false`. Implement it as
mpv `aid=no` rather than `mute`, so a silenced file also qualifies for
OWE's seamless-loop path, which skips files that have an audio track.

**Geometry (daemon).** `owed` already reads Hyprland's `monitors` JSON in
`src/daemon/hypr.c`. From it, for each group, take the monitors that are
present and enabled, with their logical position and size (after
transform and scale). The group canvas is the bounding box of those
rectangles. Each member's slice is its rectangle inside that box, as a
normalised rectangle. A group with fewer than two active members is
ignored, so its remaining monitor falls back to normal cover (this covers
single-monitor mode, `Super+Shift+M`). Recompute on Hyprland monitor
events and send the renderer a new command:

```json
{"cmd":"span","outputs":[{"name":"DP-5","canvas_w":2160,"canvas_h":1920,
  "x":0,"y":0,"w":1080,"h":1920}, ...]}
```

An empty list clears spanning.

**Drawing (renderer).**

- *Video:* today `owe_mpv_render_output` renders mpv straight into each
  output's framebuffer. For outputs in a group, render mpv once per new
  frame into an offscreen texture sized to the group canvas in physical
  pixels (canvas logical size times the group's highest scale; capped at
  the existing `max_width`/`max_height` decode limits). The canvas uses
  mpv's normal cover crop (`panscan=1.0`) for the canvas aspect. Then draw
  each member's slice of that texture to its surface with the existing
  textured-quad program in `egl.c`, which already takes `uv_offset` and
  `uv_scale`. Outputs outside a group are drawn exactly as today.
- *Stills:* `owe_still_render_output` / `_opaque` / `_overlay` already draw
  through the same program. For grouped outputs, compute the cover crop for
  the canvas, then narrow it to the member's slice. Decode size follows the
  canvas, not one output.
- *Fades and transitions* use the same per-output slice so a still-to-video
  or video-to-still fade lines up across the pair.
- Fullscreen skip, DPMS skip and the lock feed protocol are unchanged.
- *Lock feed size:* the feed reads frames back at the largest output's
  cover size (`owe_wayland_outputs_max_size` in `src/render/main.c`). When
  span groups are active, include each group canvas in that size, so a
  lock screen cropping the feed for a group gets enough pixels (for
  example, with only the two portrait sides connected, the largest single
  output is 1080x1920, too small for the 2160x1920 pair). Still capped by
  the protocol's 3840x2160 limit. This is part of `feature/span-groups`.

**Engine choice for stills (daemon).** Stock OWE hands stills to the
shell's background plugin and stops the renderer. When at least one span
group is active, the fork keeps stills on the renderer (the existing
"shell could not take the still" path) and keeps the shell background
plugin disabled. With no active group, stock behaviour.

**Tests.** Extend upstream's meson tests: span geometry (positions,
transforms, a missing member, scale), slice maths for cover crop, and the
renderer's offscreen pixel test reading back both halves of a two-output
canvas for a video and a still. All upstream tests keep passing.

**Offering upstream.** Opening pull requests to omacom/owe needs the
user's go-ahead and is not part of this work; the branches are kept ready
for it.

### 2. Packaging and installer (this repo)

All personal setup lives here, not in the fork.

- New `packaging/owe-span/PKGBUILD` in this repo: `pkgname=owe-span`,
  `provides=("owe=<upstream version>")`, `conflicts=(owe)`, source is the
  fork at the exact pinned commit, built with upstream's meson build and
  test step, installing the same files as the stock `owe` package
  (binaries, `owed.service`, pacman restart hook, `10-owe-sync`, example
  config). Nothing requires `owe` today (`pacman -Qi owe`), so swapping is
  safe, and `pacman -Syu` will not reinstall stock `owe` over it.
- New `install-owe-span.sh`:
  - Already installed check: `owe-span` installed at the pinned version and
    the managed `[span]` config matches the host profile, then print
    `already installed` and exit 0.
  - Install build dependencies through `omarchy pkg add`, build with
    `makepkg` in a cache directory, install with `sudo pacman -U` (a local
    package has no Omarchy command; document this exception).
  - Write the `[span]` groups from the host profile's `wallpaperSpan`
    (`monitor-layout.json` or `--host FILE`) and `[render] audio = false`,
    merged into the existing `~/.config/owe/config.toml` without touching
    other keys; then `owe reload-config`.
  - Leave the stock `owe-lockfeed` package alone; the fork does not change
    the lock feed protocol or its QML module. `install-lock-explorer.sh`
    ensures it is present (`omarchy pkg add owe-lockfeed`).
  - `--disable`: remove the managed `[span]` section, `omarchy pkg add owe`
    to return to stock, restart `owed`.
  - `--remove`: same as disable, plus back up the config under
    `~/.local/state/arch-setups/backups/owe-span-remove-<timestamp>/`.
- Register in `install-all.sh` before Wallpaper Controller.
- `doctor.sh`: check `owe-span` is the installed provider, at the pin, and
  that `owe config` reports the expected groups. Warn if stock `owe` is back.
- Record upstream URL, fork URL, pinned commit and the local modification in
  `PLUGINS.md` and `config/plugin-sources.json`; document the script in
  `SCRIPTS.md`.

### 3. Wallpaper Controller (original repo, new pinned commit)

- **Apply** for a Workshop `video` item or a local video: `omarchy theme bg
  set <file>` (OWE plays and spans it). For a static image: `omarchy theme
  bg set <original image>` (OWE spans it); no more per-monitor frame
  cropping.
- **Scenes and web items** are hidden from the picker and skipped by
  rotation. Their entries stay in the config untouched, so nothing is lost
  if this is ever reverted.
- **Remove** the `linux-wallpaperengine` launch path and the always-present
  black `wallpaper-controller-static` background surface. OWE owns the
  background layer alone.
- **Stop** (`Super+Alt+Q`, Gaming Mode) sets the existing opaque black still
  through `omarchy theme bg set`, which OWE draws, keeping the persistent
  stop state as today.
- **Restore** (plugin startup, Gaming Mode exit) becomes a no-op when the
  background link already points at the active wallpaper, so it never
  restarts playback needlessly.
- **Order of apply.** Today `apply` launches the renderer and then
  `apply_theme`, which runs `aether --generate` and then `ensure_transparent`,
  setting the background to black. Under OWE that black would replace the
  wallpaper. New order: save state, run `aether --generate`, then set the
  wallpaper with `omarchy theme bg set` as the very last step, so nothing a
  theme switch does to the background link can win. Check during acceptance
  whether the theme's own still flashes briefly between the two.
- **Item type.** A Workshop entry is a video only when its `project.json`
  `type` is `video` (case-insensitive) and its file has a video extension;
  everything else from the Workshop counts as a scene/web item.
- **Renderer recovery** (DPMS/topology polling, relaunch on monitor change,
  `renderer.*` compatibility lists) has nothing left to recover and is
  removed; OWE handles outputs itself.
- Aether theme sync, rotation, shortcuts and menu entry are unchanged.
- **Lock video:** remove the independent lock rotation (`lock-cycle`,
  `lock-due`, `lock-pool`, the 30-minute timer) and stop setting Lock
  Explorer's lock video. On apply, clear any lock video it set before, so
  the lock follows the desktop background (see Lock screen).
- `install-wallpaper-controller.sh` stops installing `linux-wallpaperengine-git`
  (it does not uninstall an existing copy) and stops seeding span groups for
  the controller; the span now lives in OWE's config.

### 4. Lock screen (Lock Explorer fork, new pinned commit)

Lock Explorer already spans its lock surfaces through `wallpaperSpanGroups`
(`DP-5`/`DP-4` today, using real logical positions and sizes), and reads
`~/.local/state/omarchy/current/background` for the still.

**How OWE behaves while locked** (`docs/architecture.md`, "Lock feed"):
when the session locks and a video is loaded, the daemon sends `feed`
instead of `pause`. The renderer keeps decoding, muted, into a shared-memory
ring on `lock-feed.sock`. Each lock output connects its own `LockFeed`
client; all clients see the same decode. With no client connected, the feed
pauses decoding. The feed ends before sleep, when all monitors turn off, or
when a still replaces the video. OWE's battery, blocklist and manual pause
rules still apply while locked.

For reference, Omarchy's own lock (`/usr/share/omarchy/shell/plugins/lock/`,
checked 2026-12-09) does not use the feed: it shows a cached still poster of
a video (`poster.sh`, `ffmpegthumbnailer`). The user chose a moving lock
instead.

**Lock Explorer changes** (its fork, new pinned commit):

- Background source is the current background link, as Omarchy's lock.
- **Still:** shown as today, spanned with `wallpaperSpanGroups`.
- **Video:** each lock output shows an `Owe.LockFeed` item (`import
  Owe.LockFeed`, stock `owe-lockfeed` module) with `active: true` while the
  lock surface is mapped.
  - Outputs outside a span group: the item fills the output,
    `fillMode: LockFeed.PreserveAspectCrop`.
  - Outputs in a span group: a clipping container the size of the output
    holds a `LockFeed` item sized to the whole group canvas (same
    bounding-box rule as OWE: the group members' logical rectangles) with
    `PreserveAspectCrop`, offset by minus the output's position in the
    canvas. Each output thus shows its slice of one cover-cropped picture,
    matching the desktop exactly.
  - **Fallback** while the feed is inactive or not yet delivering frames
    (README: "it should provide its own still fallback when the feed is
    inactive"): a poster frame of the video, made the way Omarchy's lock
    makes one (`ffmpegthumbnailer`, cached by path and file signature, at a
    size large enough for the 4K main monitor), spanned like a still. Never
    load the video file itself as an image (the trial logged `Unsupported
    image format` errors from `designs/Wallpaper.qml`).
- **Replace the old lock-video path.** The `video` setting and the
  QtMultimedia `VideoWallpaper`/`SpanVideo` playback on the lock surface are
  no longer used by this setup; the installer clears the `video` setting.
  Keep or remove that code by whichever leaves Lock Explorer's upstream
  merges simpler. The Explorer/Designer preview grids are unchanged.
- **Unlock:** nothing to restore; OWE returns from feed to desktop playback
  by itself. Remove the `wallpaper-controller restore` call on unlock.
- **Power:** the existing `phasedPower` schedule is unchanged. Outputs it
  turns off (DPMS) stop presenting; when all monitors are off OWE ends the
  feed itself, and the poster fallback covers the moment they wake.
- `install-lock-explorer.sh` ensures `owe-lockfeed` is installed.

## Constraints

- Follow `AGENTS.md`: one installer per software with an idempotent
  `already installed` check, registered in `install-all.sh`; `PLUGINS.md`
  and `SCRIPTS.md` updated in the same change; plugins pinned to exact
  commits; built-in Omarchy plugins stay package-managed.
- Monitors are identified by description through the host profile, never
  by hard-coded port.
- `~/.local/share/omarchy` and `/usr/share/omarchy` are not edited.

## Acceptance

- Video and still each shown spanned on the side pair, whole on main,
  checked by screenshot of each output.
- Single-monitor mode and a side monitor unplugged: remaining outputs fall
  back to cover without errors.
- Lock and unlock, once with a still and once with a video: the lock shows
  the same picture, whole on main and one picture across the side pair; a
  video keeps moving on the lock, continuing from the desktop's frame, with
  the halves lined up at the seam; after unlock the desktop video carries
  on without restarting.
- Lock with every monitor timed off by `phasedPower`, then wake: the lock
  comes back moving (poster shown briefly at most), no errors logged.
- Each OWE feature branch builds and passes upstream's tests on its own,
  on top of upstream `main`, with its new settings absent and present.
- Gaming Mode start/stop and `Super+Alt+Q` still stop and resume.
- A Workshop video with a sound track plays silently and loops without a
  visible jump.
- `omarchy update` (or `pacman -Syu`) leaves `owe-span` installed.
- `install-owe-span.sh --disable` returns to stock OWE cleanly.
- Measure renderer memory with a still showing, and CPU/GPU with a video,
  against stock OWE and today's `linux-wallpaperengine`; record in the doc.

## Left to the builder

- Exact names of new functions and files inside the fork.
- How the offscreen canvas texture is reused or resized across frames.
- PKGBUILD details (checksums via `SKIP` for a pinned git commit, `pkgver`
  scheme such as `0.2.21.span.<shortsha>`).
- Order of commits across the three repositories, as long as nothing is
  pinned here before it is pushed.
