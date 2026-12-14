# OWE Span Wallpapers Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Wallpapers play through a fork of Omarchy's OWE that spans videos and stills across the portrait side pair, Wallpaper Controller hands wallpapers to it, and Lock Explorer keeps the video moving on the lock through OWE's lock feed, spanned the same way.

**Architecture:** OWE's daemon (`owed`) turns `[span] groups` plus Hyprland's `monitors` JSON into per-output slices and sends them to the renderer (`owe-render`) as a `span` command. The renderer draws a group's video once into an offscreen canvas and each member shows its slice; stills use the same slice maths through the existing `uv_offset`/`uv_scale` shader. Wallpaper Controller calls `omarchy theme bg set`. Lock Explorer shows `Owe.LockFeed` items positioned with its existing `WallpaperSpan.viewport`.

**Tech Stack:** C11 + meson (OWE, yyjson, libmpv, EGL/GLES), Python 3 (Wallpaper Controller, this repo's tests), QML/Quickshell + Node `.cjs` tests (Lock Explorer), Bash installers, makepkg/pacman.

**Spec:** `docs/superpowers/specs/2026-12-09-owe-span-wallpapers-design.md`

## Global Constraints

- OWE fork: `https://github.com/priyeshbhawsar15/owe`, forked from `omacom/owe`, MIT licence and attribution kept.
- Two feature branches cut from upstream `main` (`bb7cf42423d38c89179bac385761a327f75b4068` at planning time): `feature/span-groups`, `feature/audio-option`. Pinned branch `priyesh/integration` merges only those two.
- With the new settings absent, OWE behaviour is unchanged; every upstream test keeps passing on each branch alone.
- No monitor names, paths, packaging or installer code in the fork; its examples use generic connectors (`DP-2`, `DP-3`).
- `[span] groups` members match a Hyprland monitor's `name` or full `description`, exactly.
- A group with fewer than two active members is ignored.
- `[render] audio = true|false`, default `true`; `false` is implemented as mpv `aid=no`.
- Lock feed protocol and the `Owe.LockFeed` module are not changed; stock `owe-lockfeed` package is used.
- This repo: one installer per software with an `already installed` check (exit 0), registered in `install-all.sh`; `PLUGINS.md` and `SCRIPTS.md` updated in the same change; exact commit pins; monitors identified by description from the host profile.
- Local package `owe-span`: `provides=("owe=<upstream version>")`, `conflicts=(owe)`; installed with `pacman -U` through `run_privileged`.
- Nothing pinned here before it is pushed.
- Build tools for development: meson/ninja from a scratch venv when not installed system-wide.

## Review Focus

1. A span member turned off (single-monitor mode, unplugged, disabled) while a video plays: remaining outputs switch to normal cover on the next Hyprland monitor event, no black or frozen output. Test: Task 2 `test_span_layout_missing_member`, Task 3 daemon test `span_cleared_when_member_disabled`.
2. Group names that match nothing (description typo, serial change): no span, normal cover, one warning, no renderer restart loop. Test: Task 2 `test_span_layout_no_match`, Task 3 `span_never_sent_for_unmatched_group`.
3. Mixed scales inside a group (e.g. a 1.5x and a 1x member): slices meet at the seam with no gap or overlap; canvas sized by the highest buffer density. Test: Task 2 `test_span_layout_mixed_scale`, Task 4 `span_canvas_size_mixed_density`.
4. Still → video → still with spans active: the shell background plugin stays disabled, the renderer keeps the still, fades line up across the pair. Test: Task 3 `still_stays_on_renderer_with_span`, Task 4 pixel test `span_still_halves`.
5. Locked with one side powered off by `phasedPower`: the other outputs keep moving, waking shows frames again; previews in Explorer never connect to the feed. Test: Task 9 `feed-active.test.cjs`.

---

## OWE fork — `feature/span-groups`

### Task 1: `[span] groups` config

**Files:**
- Modify: `src/common/config.h`, `src/common/config.c`
- Modify: `src/daemon/daemon_ipc.c` (the `config` reply)
- Modify: `config/config.toml` (commented example), `README.md` (config table)
- Test: `test/unit.c`

**Interfaces:**
- Produces in `owe_config_t`:
  `char span_groups[OWE_SPAN_MAX_GROUPS][OWE_SPAN_MAX_MEMBERS][OWE_SPAN_NAME_MAX]; int span_group_size[OWE_SPAN_MAX_GROUPS]; int span_group_count;`
  with `OWE_SPAN_MAX_GROUPS 4`, `OWE_SPAN_MAX_MEMBERS 8`, `OWE_SPAN_NAME_MAX 128` in `config.h`.
- `owe config` JSON gains `"span_groups": [["DP-2","DP-3"]]`.

- [ ] **Step 1: Failing tests** in `test/unit.c`:
  - `test_config_span_single_line`: `[span]\ngroups = [["DP-2", "DP-3"]]` → `span_group_count == 1`, `span_group_size[0] == 2`, names equal.
  - `test_config_span_multiline`: `groups = [\n  ["DP-2", "DP-3"],\n  ["Some Desc 0x1", "HDMI-A-1"],\n]` → two groups.
  - `test_config_span_invalid`: `groups = [["DP-2"` (unterminated), and a group of 9 members → `owe_config_load` returns -1, cfg unchanged.
  - `test_config_span_default`: defaults → `span_group_count == 0`.
- [ ] **Step 2:** `meson test -C build unit` → FAIL.
- [ ] **Step 3:** Implement `static bool parse_span_groups(owe_config_t *cfg, char *v)` (nested arrays of quoted strings; a one-member group is accepted and simply never activates). Change the multi-line continuation in `owe_config_load` to finish when unquoted bracket depth returns to 0, instead of at the first unquoted `]`, so nested arrays can span lines; existing `blocklist` behaviour is unchanged. Report groups in the `config` reply.
- [ ] **Step 4:** `meson test -C build` → all pass.
- [ ] **Step 5:** Commit `config: add [span] groups`.

### Task 2: Span layout from Hyprland monitors

**Files:**
- Create: `src/common/span.h`, `src/common/span.c` (added to `common_sources`)
- Test: `test/unit.c`

**Interfaces:**
- Produces:
```c
typedef struct owe_span_slice {
    char name[64];      /* connector */
    int group;          /* index into cfg->span_groups */
    double x, y, w, h;  /* member rectangle inside the group canvas, 0..1 */
} owe_span_slice_t;
/* monitors: Hyprland `monitors` JSON array. Returns slices written. */
size_t owe_span_layout(struct yyjson_val *monitors, const owe_config_t *cfg,
                       owe_span_slice_t *out, size_t cap);
/* Cover crop of a tex_w x tex_h image on a canvas of aspect canvas_aspect
 * (w/h), narrowed to slice (x, y, w, h). Writes shader uv offset and scale. */
void owe_span_cover_uv(int tex_w, int tex_h, double canvas_aspect,
                       double x, double y, double w, double h,
                       float *off_u, float *off_v, float *scale_u, float *scale_v);
```
- Logical rectangle of a monitor: position `x`,`y`; size `width`,`height` swapped when `transform` is odd, divided by `scale`. Skip `disabled: true`. Canvas = bounding box of active members.

- [ ] **Step 1: Failing tests:**
  - `test_span_layout_desk`: monitors DP-6 (0,0,3840x2160,s1.5,t0), DP-5 (2560,0,1920x1080,s1,t1, desc "Lenovo A"), DP-4 (3640,0,1920x1080,s1,t3, desc "Lenovo B"); group `["Lenovo A","Lenovo B"]` → 2 slices; DP-5 `{0,0,0.5,1}`, DP-4 `{0.5,0,0.5,1}`; DP-6 absent.
  - `test_span_layout_names`: same with `["DP-5","DP-4"]` → same result.
  - `test_span_layout_missing_member`: DP-4 `disabled: true` → 0 slices.
  - `test_span_layout_no_match`: group `["X","Y"]` → 0 slices.
  - `test_span_layout_mixed_scale`: A (0,0,2880x1620,s1.5) and B (1920,0,1920x1080,s1) → A `{0,0,0.5,1}`, B `{0.5,0,0.5,1}` (both 1920x1080 logical).
  - `test_span_cover_uv`: 1920x1080 texture, canvas aspect 2160/1920, slice `{0,0,0.5,1}` → `scale_v == 1`, `scale_u ≈ 0.316406`, `off_u ≈ 0.183594`; slice `{0.5,0,0.5,1}` → `off_u ≈ 0.5`.
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** Implement both functions in `span.c`.
- [ ] **Step 4:** run → PASS.
- [ ] **Step 5:** Commit `span: compute monitor group slices`.

### Task 3: Daemon sends spans and keeps spanned stills

**Files:**
- Modify: `src/daemon/hypr.h`, `src/daemon/hypr.c` (accessor), `src/daemon/main.c`, `src/daemon/daemon_ipc.c` (status field)
- Test: `test/daemon.py` (if its fake Hyprland can serve `monitors`; otherwise a new `test/span_daemon.py` using the same harness), `test/unit.c` for the JSON builder

**Interfaces:**
- Consumes: Task 2 `owe_span_layout`.
- Produces: `struct yyjson_doc *owed_hypr_monitors_doc(struct owed_hypr *h);`
  `int owe_span_json(const owe_span_slice_t *s, size_t n, char *out, size_t len);` in `span.c` → `{"cmd":"span","outputs":[{"name":"DP-5","group":0,"x":0,"y":0,"w":0.5,"h":1}, ...]}`.
- Renderer command `span` (Task 4 handles it). `owe status` gains `"span_outputs": <n>`.

- [ ] **Step 1: Failing tests:** `test_span_json` (exact string for the desk slices); daemon tests `span_sent_to_renderer`, `span_cleared_when_member_disabled` (empty `outputs` sent), `span_never_sent_for_unmatched_group`, `still_stays_on_renderer_with_span` (status `engine == "renderer"` for a still with an active group; `"shell"` without).
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** Implement `sync_output_spans()` next to `sync_output_skips()` with the same cache/resync rules (resend after renderer restart, after `reload-config`, on monitor changes). Add `static bool span_active(void)` (layout returns ≥ 2 slices) and change `shell_engine` in `owed_app_apply_policy` to `still && !span_active()`. When `span_active()` flips, call `owed_app_apply_policy()`.
- [ ] **Step 4:** `meson test -C build` → all pass, including `startup`, `daemon`, `busy-shell-handoff`.
- [ ] **Step 5:** Commit `daemon: send span groups to the renderer`.

### Task 4: Renderer draws spans

**Files:**
- Modify: `src/render/wayland.h` (`owe_output_t` span fields), `src/render/wayland.c` (draw loop, `owe_wayland_outputs_max_size`), `src/render/render_ipc.c` (`span` command), `src/render/egl.h`, `src/render/egl.c`, `src/render/mpv.c`, `src/render/still.c`
- Modify: `README.md` (span section, `span` IPC command), `docs/architecture.md` (one paragraph)
- Test: `test/transition.c` (offscreen pixel tests) or a new `test/span_render.c` registered like `transition`

**Interfaces:**
- Consumes: Task 3 `span` JSON; Task 2 `owe_span_cover_uv`.
- Produces:
  - `owe_output_t`: `int span_group; /* -1 none */ double span_x, span_y, span_w, span_h;`
  - `void owe_egl_draw_texture_uv(struct owe_egl *egl, struct owe_output *out, unsigned int tex, float alpha, float off_u, float off_v, float scale_u, float scale_v, bool blend);` — the existing `owe_egl_draw_texture` and `_overlay` compute their cover uv, then call it (or, for spanned outputs, `owe_span_cover_uv`).
  - `void owe_mpv_render_span(struct owe_mpv *m, struct owe_output *out);` renders the group canvas once per draw pass into an FBO texture of size `max over members(buffer_w / span_w) x max(buffer_h / span_h)` (capped at 3840x2160 per axis... use upstream `max_width`/`max_height`-style cap of 3840x2160) with `FLIP_Y = 0`, then draws the member slice.
  - `owe_wayland_outputs_max_size` includes each active group canvas.

- [ ] **Step 1: Failing tests:** `span_video_halves` (two fake outputs in one group showing a left-red/right-blue test video: left output reads red, right output reads blue at its centre), `span_still_halves` (same with a still), `span_canvas_size_mixed_density` (canvas size from mixed buffer densities), `no_span_unchanged` (outputs without span draw identical pixels to before).
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** Implement. Video: spanned outputs call `owe_mpv_render_span` instead of `owe_mpv_render_output`; canvas texture is recreated only on size change and freed with the mpv context. Stills, opaque stills and overlays use the slice uv. Clearing `span` (empty list) restores stock drawing.
- [ ] **Step 4:** `meson test -C build` → all pass.
- [ ] **Step 5:** Commit `render: draw span groups as one picture`; push `feature/span-groups`.

## OWE fork — `feature/audio-option`

### Task 5: `[render] audio`

**Files:** `src/common/config.{h,c}`, `src/render/mpv.c` (or the daemon `load` command, whichever path upstream uses for per-load options), `config/config.toml`, `README.md` (Audio section), `test/unit.c`

**Interfaces:** `bool render_audio;` in `owe_config_t` (default `true`); `owe config` reports `"audio"`.

- [ ] **Step 1: Failing tests:** `test_config_audio` (default true, `audio = false` parses, `audio = maybe` invalid); a loop test that a file with an audio track is treated as audio-free when `audio=false` (seamless-loop path in `loop_copy_length`).
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3:** Implement: when false, set mpv `aid=no` for wallpaper loads and skip the "it has an audio track" loop exclusion.
- [ ] **Step 4:** `meson test -C build` → all pass.
- [ ] **Step 5:** Commit `config: add [render] audio`; push `feature/audio-option`.

### Task 6: Integration branch

- [ ] **Step 1:** `priyesh/integration` = upstream `main` + merge `feature/span-groups` + merge `feature/audio-option`.
- [ ] **Step 2:** `meson test -C build` → all pass. Record the commit SHA.
- [ ] **Step 3:** Push. The SHA is the pin for Task 10.

## Wallpaper Controller (`priyeshbhawsar15/omawallpaper-manager`)

### Task 7: Hand wallpapers to OWE

**Files:** `bin/wallpaper-controller`, `Service.qml`, `Controller.qml` (only if it lists scene items itself), `README.md`, `tests/test_wallpaper_controller.py`, `tests/test_recovery.py` (delete or rewrite), `tests/test_black_surface.py` (delete)

**Interfaces:**
- CLI keeps: `entries | active | apply ID | cycle | due | add-static PATH... | remove-static ID | toggle-cycle ID | settings ENABLED MINUTES | restore | stop | migrate-legacy`.
- CLI drops: `lock-cycle | lock-due | lock-restore | lock-active | lock-pool`.
- `def media_path(entry) -> str | None` — static: its file; Workshop: `project.json` `file` when `type` (case-insensitive) is `video` and the extension is in `VIDEO_EXTENSIONS`; else `None`.
- `entries()` lists only entries with a `media_path`; config entries for scenes are kept untouched.

- [ ] **Step 1: Failing tests:** `test_apply_video_sets_background` (fake `omarchy-theme-bg-set` on PATH records its argument = the Workshop mp4), `test_apply_static_sets_original_image`, `test_scene_hidden_and_skipped` (scene in cycle is not listed and `cycle` skips it), `test_theme_before_background` (call log order: `aether --generate` then `omarchy-theme-bg-set`), `test_restore_noop_when_current` (no calls when the link already points at the media), `test_stop_sets_black`, `test_apply_clears_lock_video` (`omarchy-shell lock setVideo none` called once when a previous lock video was set by the controller).
- [ ] **Step 2:** `python3 -m pytest tests` → FAIL.
- [ ] **Step 3:** Implement; remove `launch_live`, frame cropping, renderer recovery, lock rotation, and the `wallpaper-controller-static` surface in `Service.qml` (and its timers).
- [ ] **Step 4:** tests → PASS; `qmllint`-free parse check with the repo's existing method.
- [ ] **Step 5:** Commit, push to `main`; record SHA.

## Lock Explorer fork (`priyeshbhawsar15/omarchy-lock-explorer`, from pin `47a9a8a`)

### Task 8: Video background shows a poster frame

**Files:** Create `lock-poster.sh`; modify `Service.qml` (where `backgroundPath` is set from the background link); test `tests/test_lock_poster.py`

**Interfaces:**
- `lock-poster.sh <video>` prints a cached JPEG path: `${XDG_CACHE_HOME:-~/.cache}/lock-explorer/poster/poster-<sha256(path\nsignature)>.jpg`, made by `ffmpegthumbnailer -s 3840`, keeps only the newest poster (Omarchy `poster.sh` behaviour, larger size).
- Service: `property string backgroundVideoPath` (the video, or "") and `backgroundPath` = poster for videos (empty until made), so every design and preview draws the poster unchanged.

- [ ] **Step 1: Failing tests:** `test_poster_created` (ffmpeg-generated 2 s clip → path exists, JPEG), `test_poster_cached` (second call same path, no regeneration), `test_poster_replaced` (touch video → new path, old deleted).
- [ ] **Step 2–4:** implement, run → PASS.
- [ ] **Step 5:** Commit.

### Task 9: Spanned lock feed and spanned stills

**Files:** Create `designs/SpanFeed.qml`; modify `designs/Wallpaper.qml`, `designs/DesignBase.qml` (`property bool feedLive`), `LockHost.qml` (pass-through), `Service.qml` (real lock surfaces only: `feedLive: root.locked && root.backgroundVideoPath.length > 0`; remove `wallpaper-controller restore` on unlock), `WallpaperSpan.js` (add `feedActive(...)` helper), `README.md` fork notes; tests `tests/wallpaper-span.test.cjs`, new `tests/feed-active.test.cjs`, existing `qml-syntax-report.test.py`

**Interfaces:**
- `WallpaperSpan.feedActive(lock) -> bool`: true only when `lock.feedLive && lock.videoPlaying !== false`.
- `SpanFeed.qml`: properties `lock`, `active`; imports `Owe.LockFeed`; one `LockFeed { fillMode: LockFeed.PreserveAspectCrop; active: ... }` sized and offset by `WallpaperSpan.viewport(screenName, screens, lock.wallpaperSpanGroups)` inside a clipping `Item`, as `SpanVideo.qml` does. Loaded by URL through a `Loader` so designs still build without the module (load error → poster stays).
- `Wallpaper.qml`: the still `stack` content is placed with the same viewport (spanned stills); `SpanFeed` sits above it and below the dim/vignette layers.

- [ ] **Step 1: Failing tests:** `feed-active.test.cjs` (`feedLive` false in previews → inactive; locked + video + videoPlaying → active; videoPlaying false (powered-off side) → inactive), `wallpaper-span.test.cjs` adds a still-viewport case (desk geometry → DP-5 `{width:2,x:0}`, DP-4 `{width:2,x:-1}`), `qml-syntax-report.test.py` covers `SpanFeed.qml`.
- [ ] **Step 2–4:** implement, run all suites (`node --test tests/*.cjs`, `python3 -m pytest tests`) → PASS.
- [ ] **Step 5:** Commit, push branch `feature/owe-lock-feed`; record SHA.

## This repository

### Task 10: `owe-span` package and installer

**Files:** Create `packaging/owe-span/PKGBUILD`, `install-owe-span.sh`, `owe/owe-config.py` (merges managed keys into `~/.config/owe/config.toml`); modify `install-all.sh` (before `install-wallpaper-controller.sh`), `config/features.json`, `config/plugin-sources.json`, `doctor.sh` checks (where existing checks live), `SCRIPTS.md`, `PLUGINS.md`; test `tests/test_owe_span.py`

**Interfaces:**
- `owe/owe-config.py --layout FILE --config FILE (--check | --write | --clear)`: managed keys are `[span] groups` (descriptions of `wallpaperSpan` roles, empty when the profile has none) and `[render] audio = false`; other keys and comments preserved; `--check` exits 0 when current.
- `install-owe-span.sh [--disable|--remove]`; already installed = `pacman -Q owe-span` at `pkgver` of the pin and `--check` passes.
- PKGBUILD: `pkgname=owe-span`, `pkgver=0.2.21.r<n>.<shortsha>` of the pin, `source=("git+https://github.com/priyeshbhawsar15/owe.git#commit=<pin>")`, `sha256sums=(SKIP)`, `provides=("owe=0.2.21")`, `conflicts=(owe)`, builds with meson, runs `meson test`, installs the same file list as stock `owe` (`pacman -Ql owe`).

- [ ] **Step 1: Failing tests:** `test_config_write_desk` (desk layout → `groups = [["Lenovo Group Limited LEN S22e-19 0x01010101", "Lenovo Group Limited LEN S22e-19 0x59333830"]]`, `audio = false`), `test_config_preserves_other_keys`, `test_config_idempotent` (`--check` 0 after `--write`), `test_config_laptop_empty_groups` (`profiles/laptop.json`), `test_clear_removes_only_managed`, `test_installer_registered` (in `install-all.sh` before Wallpaper Controller; in `features.json`), `test_pkgbuild_pin_matches_sources`.
- [ ] **Step 2–4:** implement, `python3 tests/run.py` → PASS; `bash -n` on the installer.
- [ ] **Step 5:** Commit.

### Task 11: Point Wallpaper Controller and Lock Explorer at the new commits

**Files:** `install-wallpaper-controller.sh` (pin; drop `linux-wallpaperengine-git` from dependencies), `hypr/scripts/monitor-layout.py` (stop writing `spanGroups` into `wallpaper-controller.json`), `install-lock-explorer.sh` (pin; `omarchy pkg add owe-lockfeed` when missing; clear the plugin entry's `video` setting), `config/plugin-sources.json`, `install-gaming-mode.sh`/`gaming/` only if they reference `linux-wallpaperengine`, `PLUGINS.md`, `SCRIPTS.md`; tests `tests/test_monitor_layout.py`, `tests/test_wallpaper_transactions.py`, `tests/test_plugin_lifecycle.py` as affected

- [ ] **Step 1:** Update the affected tests' expectations first; run → FAIL.
- [ ] **Step 2:** Implement; run `python3 tests/run.py` → PASS.
- [ ] **Step 3:** Commit.

### Task 12: Deploy and accept on the desk

- [ ] **Step 1:** User runs `./install-owe-span.sh` in a terminal (needs `sudo`), then `./install-wallpaper-controller.sh` and `./install-lock-explorer.sh`.
- [ ] **Step 2:** Apply a Workshop video and a still; screenshot each output (`grim -o`): whole on DP-6, one picture across DP-5/DP-4.
- [ ] **Step 3:** `Super+Shift+M` single-monitor mode and back: no errors in `journalctl --user -u owed`.
- [ ] **Step 4:** User locks and unlocks once with a video, once with a still: moving, spanned lock; desktop continues.
- [ ] **Step 5:** Measure `owe-render` RSS with a still and CPU/GPU with a video; record in `PLUGINS.md`.
- [ ] **Step 6:** Open the pull request for this repository.
