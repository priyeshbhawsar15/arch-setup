# Omalauncher · Widget design and behavior

19 December 2026 · Reproduction guide

- [Home at a glance](#map)
- [Appearance and navigation](#shared)
- [Bedroom controls](#bedroom)
- [The 3D room](#room)
- [Today and the planner](#day)
- [Workspace](#workspace)
- [Media and notifications](#media)
- [Fetch](#fetch)
- [Today weather widget](#weather)
- [Dash and Controls](#dash)
- [Drawer, key bar and recents](#drawer)
- [Optional wallpapers](#ambience)
- [Data and dependencies](#interfaces)
- [Reproduction checklist](#qa)
- [Bundled widget examples](#examples)

<a id="map"></a>

## 01 · Home at a glance

Four full-screen faces lead into one six-column grid. Home opens on the second face. Swipe horizontally for adjacent pages, up for the drawer and down for Dash. Double-tap has no assigned panel.

![01  Bedroom](visuals/bedroom.svg)

*SVG · 01  Bedroom*

![02  Today · Home](visuals/day.svg)

*SVG · 02  Today · Home*

![03  Workspace](visuals/workspace.png)

*PNG · 03  Workspace*

![04  Media](visuals/media.svg)

*SVG · 04  Media*

### The page order is part of the design

|Position|View|Source in the reference folder|
|---|---|---|
|−3|Bedroom, including 3D room|market-face-hermes-os-the-guide.owl|
|−2|Today, the clock and planner|market-face-hermes-os-the-guide.2.owl|
|−1|Workspace|market-face-hermes-os-the-guide.3.owl|
|0|Media|market-face-hermes-os-the-guide.4.owl|
|1 · left|Fetch at (0, 0) · 3×3|market-simonschubert-fetch.owl|
|1 · right|Today at (3, 0) · 3×3|market-simonschubert-today.owl|

![05a  Fetch · saved tile](visuals/fetch-tile.png)

*PNG · 05a  Fetch · saved tile*

![05b  Today · populated tile](visuals/weather-tile.svg)

*SVG · 05b  Today · populated tile*

### Which Today?

The full-screen Today face combines a clock, animated sky, calendar and tasks. The smaller Today widget is a separate date and weather display. It has its own city, unit selection, refresh behavior and expanded screen. Changing its city leaves the face alone.

### Reading the references

The source of truth is the installed Owl layout and its handlers on 19 December 2026. Follow the visible controls where legacy comments mention older page names, tabs or menu bars. Measurements are in dp and text sizes in sp unless marked px. Geometry and source line references refer to this snapshot.

**PNG** labels identify saved launcher previews or earlier room lighting tests. Their values are historical. **SVG** labels identify diagrams drawn from the current layout with sample data, simplified icons and substitute artwork. For exact shapes, use the bundled Owl drawing commands. The diagrams show touch targets but do not operate the phone.

The companion archive contains this guide in Markdown, all illustrations, source listings with a `.txt` suffix, configuration examples, sample data, an inventory with hashes and the local Owl manual. Begin with `START-HERE.md`. The HTML guide works offline by itself.

<a id="shared"></a>

## 02 · Appearance and navigation

Place the four faces edge to edge, with the system status bar visible. Use one shared header, bottom dock and popup implementation. The dock icons launch destinations. Horizontal swipes change pages.

![Style tray · shared across four faces](visuals/style.svg)

*SVG · Style tray · shared across four faces*

### Frame and typography

|Part|Implementation|
|---|---|
|Canvas|Use measured width W and height H. Fallback 420 × 933. Apply left and right safe insets to horizontal padding.|
|Usable body|Top gap = max(screenTop, 24) + 10. Bottom gap = max(screenInset, 16). Reserve 84 for the dock. Subtract all three from H.|
|Title|Cabin 30/600, 24 side padding. Right side has a 76 × 44 Style target with an 18 half-filled circle and a 15/600 label.|
|Text|Default 16/500. Use 13/700 accent captions, 13 quiet notes and single-line labels. Let explicit descriptions wrap.|
|Button|46 high, radius 20. Center 15/600 text. Fill selected controls with the active color.|
|Link|54 high, radius 20, 16 horizontal inset, gap 8. Left title 17/600 expands. Right note 14 ends with a chevron where applicable.|
|Tray|Anchor above the 1-high spacer before the dock. Center it, gap 2, radius 26, width W minus side insets. Blend paper 24% toward ink. Pad 16 horizontally, 10 above and 16 below. Keep the 23/600 heading and 78-wide Close action above a scrolling list with gap 9.|

### Color recipes

The saved launcher theme is **Void**. Guide settings select **Follow theme**, distraction-free off and battery saver on. Use `mix(a,b,f)` for the fraction f of b added to a. Ink is `#090913`, gold `#F5C492` and critical red `#852D42`.

- **Follow theme** starts with `mix(mix(#030306, background, .15), accent, .13)` for paper. Type is `mix(#F5F3FB, foreground, .10)`. Tone is accent blended 57% toward white. Blend paper 8.5% toward tone for panels, then panels 18% toward tone for active controls.
- **AMOLED black** uses paper `#000000`, type `#EFEFF2`, panel `#131417` and the pastel tone for that page. Use the same 18% active blend. In every mode, quiet text is type blended 16% toward paper.

|Dark pastel|Paper|Type|Tone|Panel|Active|
|---|---|---|---|---|---|
|Bedroom|#784A40|#FFF1E4|#FFD4AD|#5B3731|#845145|
|Today|#354E6B|#F5F1E9|#BDDFFF|#263D58|#405B7C|
|Workspace|#275D54|#F1F7ED|#AEEAD3|#1B453F|#2C675E|
|Media|#3E385D|#F8F1FF|#D9C7FF|#302A4D|#584D78|

### Dock and popups

1. Place a 35 × 4 rounded handle at 32% type opacity in an 88 × 22 hit area. Tap it to show Shortcuts. Below, arrange seven equal 58-high targets with 26 line icons, gap 6 and 11.5/600 centered captions.
2. From left to right use Social, Work, Camera, Google, Brave, Spend and Life. The four folder names come from the first four configured groups. Resolve each activity against the drawer, accepting its key with or without the `a:` prefix. Drop missing apps and preserve order.
3. Tap a folder for three-column rows of 42 icons and 13 labels. Tap an app to close and launch. The center three actions open camera, Google Search and Brave. Hold Google for voice search, falling back to its main activity. Hold another dock icon for Shortcuts.
4. Shortcuts shows the folders, the three direct actions, up to nine recents and App drawer. Distraction-free substitutes a centered 158-wide Shortcuts button for the seven icons. Both Close and outside dismissal clear the pane and folder index.
5. Style has the three palette options, Distraction-free, Battery saver, More shortcuts and Launcher theme. Show a tick on the selected palette. Apply pending palette changes immediately. Serialize writes through `guide-action`, show Saving… or Save failed · try again and use the newer revision of the pushed or on-disk preferences.

### Motion

Respect both Android saver and the Guide saver. Either one enables saving. Normal frame targets for the four flat pages are 8, 8, 8 and 12 fps. Saver or distraction-free reduces them to 2. The 3D room has its own rates. A small black cat can visit the sky, Workspace or Media on a rotating schedule when both modes are off. Changing frames does not change data polling intervals.

**Source** · Use the second face lines 49–272 and 735–753 for the common components. Use `style.toml` and `defaults.toml` together for the grid. It has 6 inner and outer gaps, 2-wide themed outlines, 0.88 tile opacity, frost on and corner scale 0.5. The recent-app strip is off.

<a id="bedroom"></a>

## 03 · Bedroom controls

The photo absorbs extra height. Keep the three device tiles, their controls and the shared dock aligned below it. The user can switch to a 3D view of the same devices.

![Controls · sample photo and readings](visuals/bedroom.svg)

*SVG · Controls · sample photo and readings*

### Photo and device row

Start 14 below the title. Give the photo 22 side margins, radius 18 and a cover crop. Load just the current and next pictures. Fade the current image to 76% opacity over 1,200 ms with ease. Put date and optional place at lower left and a favorite heart at right. A matching anniversary reads “On this day · year”.

Tap to advance one photo. Hold to open Immich. Advance hourly and check the local index hourly, reusing a valid batch for 12 hours. Distinguish Connect Immich, Fetching photos and Immich is out of reach. Show the controls even with no photos.

Leave 12 below the image. The controls use a 10 vertical gap. Put the 46-high comfort summary opposite More. Report Warm at 27°C or above, Cool below 20°C, then Humid above 65% RH, Dry below 35% or Mild. Missing temperature suppresses the adjective. Show Connecting… before the first snapshot and Offline on failure.

**Tile geometry** · Divide the usable width minus 44 side padding and two 7 gaps into three equal floored widths. Height is the smaller of that width and 98. Radius 18. Center a 30 icon, 13 uppercase label and 11.5 status. Set an unavailable tile to 55% opacity and display a dash. Put a 22 status disk 8 from top and right, with a 9 gold dot when on.

|Target|Tap|Hold or result|
|---|---|---|
|Comfort summary|Open weather sheet|24-hour indoor and outdoor temperature and humidity plots, then local forecast in rows of four. Distinguish loading from unavailable.|
|Ceiling|Toggle the group|Hold for Ceiling 1, Ceiling 2 and Tube light.|
|Mood light|Toggle the group|Hold for brightness and color. When on, show percentage and lit count out of three.|
|Fan|Toggle the fan|No hold action in this view.|
|AC|Open the device card|The key shows Off or the target temperature. Power lives inside the card.|
|Scenes or Try…|Open the same sheet|The suggestion favors Gaming when the PC runs, Cozy Red from 22:00 to 05:59, Mood from 18:00 to 21:59, otherwise Focus.|
|Lights off|Send the off scene immediately|Show Sending…, then Sent ✓ or Failed.|
|More|Open secondary controls|Night light and AC display toggle directly. LED plug has a second screen with Cancel. Also show Bedtime, uptime, read-only PC plug, radar, weather and Home Assistant.|

### Sheets and feedback

Anchor the device sheet above the row, radius 24, gap 6 and width equal to the three tiles plus gaps. Use 16 padding in the general sheet. Arrange Mood, Cozy Red, Chill / Ocean, Nature, Party / Rainbow, Focus, Gaming as three columns of 46-high choices. Below them, Sunrise and Stop alarm send wake-up actions. Love note shows automation state and last trigger with a return link.

For direct controls, require an online snapshot, an idle command slot and readiness where provided. Replace the dot with an ellipsis, then a check or cross for 5 seconds. Schedule a fresh read 3 seconds after a response. A command acknowledgment alone does not establish device state.

### PC and Bedtime

- **Gaming PC** opens a tray with OS and watts. Off offers either OS to start. Linux shows Lock, Dark, Sides, optional Unlock via a locally configured HTTPS approval link, Switch OS and Off. Windows shows Lock, Switch OS and Off. Unavailable has no power actions.
- **Switch or shut down** when running replaces actions with a question and Cancel plus a red Restart or Shut down choice. Expire confirmation after 15 seconds. Clear it on OS, view or focus changes. The PC plug reading has no toggle.
- **PC watts** or Power history requests a 24-hour chart. Draw 6-wide bars at their true times in 140 height, scaling to peak watts. Keep gaps where samples are absent. Show approximate kWh only from the separate monotonic meter spanning over 23 hours. Fewer than two readings gives Loading… or No readings available.
- **Bedtime** starts with all Keep and remembers choices. Cycle fan Keep → Off → On → Keep. Lights and AC can turn off. PC can lock if running. Only show Review routine with a valid online action. Snapshot the OS for review, list changes and require Run bedtime now. Block duplicate sends and require another review if the OS changed. Show success or partial failure and allow editing.

Distraction-free hides the watts, suggestion and Bedtime row. Power history remains under Gaming PC and Bedtime under More. The 108 × 54 highlighted 3D room button persists the selected view.

**Source** · First face lines 316–765 cover photo, status, PC and sheets, 769–850 cover Bedtime, and 11868–11965 cover feedback and the main keys.

<a id="room"></a>

## 04 · The 3D room

The room replaces the upper part of Bedroom and shares its status snapshot. Draw a perspective cutaway with a bed on the right, desk and monitor at the back, curtained windows, floor props and a moving cat. Keep the panels readable against both dim and bright lighting.

![Earlier lighting test · lights off](visuals/room-lights-off.png)

*PNG · Earlier lighting test · lights off*

![Earlier test · colored accents](visuals/room-mixed-lighting.png)

*PNG · Earlier test · colored accents*

![Earlier test · overhead and accents](visuals/room-overhead-lighting.png)

*PNG · Earlier test · overhead and accents*

These tests show the model and lighting. Omit their test heading. The current 58-high footer has the room name and status, Style and a 112 × 42 Controls key above the standard dock. Controls sets `homeView` back to `guide`.

### Camera and touch

1. Reserve screenTop + 58 for the header, with a 36 replay/back button, centered connection errors and right-aligned temperature. Use a clipped canvas. Start yaw at 32°, elevation 36°, settling toward 35°. Use a 40° vertical field of view. Scale distance with `u = max(.05, tan(20°) × W / canvasHeight)`. The full distance is `3.65/u`, zoom `1.4/u` and device distance `deviceWidth/u`.
2. A horizontal drag captures the gesture. Change yaw by −0.32° per horizontal dp. Add 0.15° per vertical dp to tilt offset, bounded to −26…34°. Clamp final elevation to 4…75°. Leave initial vertical swipes to the launcher.
3. Project the visible device anchors each frame. Skip anchors on walls with opacity ≤0.5. Measure distance from the tap to the projected point shifted up 14. In overview, a hit within 160 enters zoom. In zoom, under 58 opens the device, under 230 retargets, otherwise return to overview.
4. Show white name pills and colored status dots only on zoom or selection. Dim the room behind a selected model, slide in its control card and focus the camera above that card. Tap the canvas to exit. A close tap on the selected photo changes it when alternatives exist. Restore prior yaw on leaving photos. The header arrow exits zoom or a card. In overview it replays the scan.

### Bottom panel and device cards

Group six scene buttons in two rows, Mood / Multicolor / Gaming and Cozy / Party / Off. Highlight the last scene for 3 seconds. The second panel has a small handle and two rows of 56-high, radius-16 tiles. Lights / Mood / Fan sit above AC / PC / Room. Use 8 gaps and a 24 outer radius. The room reading is passive. Online taps toggle devices directly except PC, which opens controls. Hold a device to open its card.

|Card|Reproduction details|
|---|---|
|Lights and fan|Use one 54 circular power target. Lights also has three individually selectable fixtures. The fan spins up and coasts with state.|
|Mood|Preview brightness 1–100%, white temperature 2,000–6,500 K, hue 0–360° and saturation 0–100%. Commit on tap or drag end. Keep drag previews up to 20 s. Seven color swatches set RGB immediately.|
|AC|Animate the vane and card on power request. Hold the requested state for up to 25 s. Wait for confirmed power before accepting settings. Use Cool, Dry, Auto, Heat or Fan, 16–30° in single steps, Auto/Low/Med/High fan, Swing/Top/High/Mid/Low/Bottom, Normal/Eco/Boost/Clean and display toggle.|
|PC and photos|Reuse the PC confirmation flow. For photos show date and location when available, random next and Open Immich. Use a matching aspect mesh.|

### Rendering order

Use the original embedded meshes and textures in the first listing for exact geometry. Draw the floor, contact shadows, mat and light pools, then visible walls back to front, furniture and devices, ambient effects, the selected object and labels. Fade occluding walls. Animate the opening scan, PC glow, fan, air flow and cat independently.

Target 30 fps while settling, 20 during cat activity, 12 with fan or AC running and 3 at rest. A fully focused static device uses 3. Saver uses 16 while settling and 3 otherwise. Use elapsed time for all transitions.

**Source** · First face lines 882–1134 define device state, 1262–1310 the anchor and camera math, 1657–2154 the controls, and 11966–12400 the rendered scene and footer. Preserve the generated assets between the controls and the view code.

<a id="day"></a>

## 05 · Today and the planner

The date replaces the usual page title. The oversized clock and temperature sit above a full-width sky. Let unused vertical space separate the current task from the Day details link, which stays above the dock.

![Night sky · one task and no current event](visuals/day.svg)

*SVG · Night sky · one task and no current event*

### Main screen

|Region|Layout and interaction|
|---|---|
|Date|24 inset, 44-high target, 20/600 tone text formatted EEEE, d MMM. Tap resets the month offset and selection, then opens Month.|
|Clock|24-hour HH:mm. Size min(88, 0.21 × W), weight 500, tracking −3. It is a display.|
|Weather|Right-align temperature at 40 and description at 15, up to two lines. Show —° while unavailable. Indicate the fallback city or IP estimate when relevant. Tap for Day details.|
|Room and Ireland|44-high row, 16 quiet text. Tap for paired local and Europe/Dublin times at +0, 2, 4, 8, 12, 16 and 24 h. Include the Irish weekday if different. Offer AirPods permission here on supported devices. Show available L/R/Case/Max percentages on the face only while connected.|
|Sky|Height clamp(0.26 × body height, 132, 202). Tap opens Day details. Below 620 body height shrink the 20 and 25 surrounding spacers to 4 and 6.|
|Up next|First ongoing or same-day entry among the first four non-ended events. Display its title at 21 and relative or local time in the caption. Tap opens that event.|
|Focus task|Use a 13 uppercase caption and two lines at 21. Tap the text to open its source note. Hold it or tap Pin/Edit for the picker. The › key cycles tasks when there is more than one.|
|Day details|Full-width link with counts for open tasks and loaded calendar entries. Distraction-free hides these counts, the event and task. The link still opens the planner.|

### Drawing the sky

Clip the scene at both sides. Set ground y to height − 9. Convert sunrise and sunset to minutes, using 07:00 and 19:00 for drawing if absent. For day, let f be the elapsed fraction from sunrise to sunset. For night, use sunset to the following sunrise, wrapping at midnight. Draw x = 40 + (W − 80)f and y = ground − sin(πf) × min(ground − 34, 0.36 × (W − 80)).

Draw a dotted arc, sun and rays by day, lunar phase and twinkling crosses by night. Layer clouds, weather-specific rain or snow, hills, trees and a small figure. Add warm halo near the ends of daylight. The source includes occasional moving details. The caption prioritizes a timed event starting within an hour or underway, current rain, then ≥50% rain within the next nine hours, then due or scheduled tasks. Add a sunrise or sunset countdown when astronomy is available.

### Three secondary views

- **Month** uses a Monday-first 7 × 6 grid with 42-high cells, radius 14 and 4-dp event dots. Previous and next stop at ±12 months. Blank dates outside the month. Use panel for today and active for selection. Selecting a date reveals loaded events or a message about missing entries. The 14-day feed limits dots even when browsing farther. Offer Open calendar.
- **Day details** opens with a linked weather summary, optional home city/IP switch, sunrise and sunset, temperature plot and alarm link. Place a 380-high planner below. The 148-high plot (140 when wide) uses a 14 × 6 grid, tone line for outside, gold for room history, rain bars and a Now marker. Plot the past 24 hours and the upcoming forecast on one scale with 1° padding. Show a missing-data message separately on either side.
- **Focus task** offers Unpin if applicable and up to 80 tasks. Persist identity as file path, a vertical bar and full task text. Place a matching pin first, then due or scheduled on or before today, then remaining tasks without duplication. Reset the carousel on pin or unpin. A renamed task can lose the match.

### Planner details

Fill up to four 47-high cards in pairs. Place events first, or an Allow calendar / Nothing planned fallback, then alarm and forecast where space remains. The event, alarm and forecast open their respective destinations. Calendar access requires a deliberate tap.

Use wrapping 34-high filter chips for Tasks and populated Personal, Homelab, Project, Inbox and Work areas. Tapping Tasks while already selected opens the dashboard in Obsidian. Give the list its own scroll in a radius-18 panel. Each 44-high row opens its note. Priority is a 14-dp circle, crimson, gold, filled cream, outline or faint outline in descending order. It does not complete a task. Show Overdue, Today, Tmrw or date at right, falling back to area on the unfiltered list.

Handle reading, missing folder permission, error, stale cache and all done separately. A failed task source makes the Tasks heading open launcher settings. A stale list gets a saved-list notice. Keep “All tasks in Obsidian” available.

**Source** · Second face lines 13–42 and 273–333 define data and units, 334–505 sky and chart, 506–650 planner, 651–733 menus, 754–819 main view.

<a id="workspace"></a>

## 06 · Workspace

Read the agent status and usage in the upper half. Put tools and the app selector below. Sessions and New stay beside each other just above the dock. The illustration, meters and tabs each have separate actions.

![Saved launcher preview · usage is historical](visuals/workspace.png)

*PNG · Saved launcher preview · usage is historical*

### Status and usage

Use a 24 side inset on the status row and 22 elsewhere. Set the body gap to 23 or 12 when body height is below 660. Put the 13 uppercase caption, 22/600 status and 14 provider counts beside the desk. Animate the monitor during work or focus. When a timer runs, show the countdown on the monitor.

The status priority is Needs input, then active project folder or provider, then Idle. Count non-idle Claude sessions and running Codex processes. A recent pending Codex question qualifies for Needs input for two hours. Tap status to open Sessions. Tap the desk for Focus.

Use equal cards 12 apart, radius 22, 12 horizontal and 14 vertical padding. Place provider at 18 and plan at 11. Center an 88 square with a radius-39 ring, 7 stroke and round ends. Sweep 3.6° per percentage point used, clamped to 0–100. Use gold from 90% on the primary ring. Put the secondary percentage above a 5-high track. A dash means no reading. Zero is a valid value.

Tap either meter for **remaining** percentages and resets, scoped limits where available, app launch and a comparison of headroom. Keep each provider’s limits separate. Window names follow provider durations. Hold Claude for its Android app, Codex for usage settings. Distinguish loading, no login, offline and Linux unavailable.

### Tools

|Control|Expected behavior|
|---|---|
|Focus · 25m|Open 5/15/25/30/45/60 minute choices with 25 highlighted. Persist the end timestamp. Use ceiling minutes for the key and mm:ss on the desk. Offer Stop while active. At expiry reset, vibrate and issue a local break notification.|
|＋ Inbox|Three-line field with radius 14 and padding 12. Reject blank or duplicate saves. Save a new Markdown file in the configured Obsidian inbox. Show Saving…, retain the draft on failure and close with haptic feedback on success.|
|GitHub|Fetch public activity on demand. Provide Pull requests, Issues, item links and repositories by last push. Show loading, open count or offline. Only follow returned links beginning with the expected GitHub HTTPS origin.|
|Agents|Show up to three installed agents, Remote and Add. Open the selected agent or agent settings. Remote launches the helper terminal if inactive and opens Claude if already active. Hold to open that terminal.|
|AI apps|Switch the highlighted segment, 44 high with radius 20. Filter installed personal apps by known packages and AI & dev category. Use 3–6 columns from floor((W − 32)/58). Tap to open.|

Distraction-free removes both meters, the segmented selector and its icon rows. It retains status, desk, all three tools, Sessions and New.

### Sessions

Combine live Claude sessions first, then past Claude and Codex entries by descending modification time. Remove past Claude duplicates and take four total. Session tiles lead to actions one level deeper. Show the working directory and a Back row. Offer Resume for Codex or non-running Claude, New here for that provider, Shell here and Copy path. Copy leaves the menu open. Terminal launches close it. Safely quote paths and IDs in an implementation.

The separate ＋ New key opens a chooser for Claude, Codex and Agent settings. The first two launch Android apps. They have a different destination from the per-session terminal actions.

**Source** · Third face lines 302–425 define activity, limits and app layout, 426–525 agents and sessions, 526–647 tools and menus, 648–768 illustration and page. In the archive, the private provider and session readers at 15–72 are replaced by adapter markers.

<a id="media"></a>

## 07 · Media and notifications

The fishbowl sets the pace of the player. Audio actions, track position and volume stay in the main column. Notifications open in a separate tray, keeping message text off the face.

![Paused player · sample data with fallback artwork](visuals/media.svg)

*SVG · Paused player · sample data with fallback artwork*

### Playback

Use gap 16, or 8 below 660 body height. Center a 128-high glass bowl with water, highlights, gravel, plants and a small fish. Its swimming phase advances at 0.95 while playing and 0.20 otherwise. When cover art is present, derive a faint tint from three samples, subtract average brightness and fade toward the bottom. Disable tint under saver, distraction-free or AMOLED. Distraction-free uses a 34 spacer instead of the bowl.

|Region|Visual and interaction rules|
|---|---|
|Now playing|13 caption and player name. Art is 108 square, 90 in landscape, outer radius 19 and clip radius 16. Crop to cover at 83% opacity. Fall back to concentric rings with a gold center. Tap the art to open the player.|
|Track|Status 12 with 2.5 tracking, title 22/600 up to three lines and uppercase artist or album 13.5 up to two lines. Distinguish Playing, Paused, Silence and No access. Missing title shows a 16 instruction.|
|Equalizer|28 bars with every seventh gold starting at the fourth. Use synthetic sine motion in 24 height while playing. Pause flattens them to height 4 in an 8 band.|
|Transport|Three radius-22 buttons, height 48 and gap 6, widths 1 / 1.3 / 1. Previous and Next send transport actions. Center toggles play/pause, or opens Spotify when installed, else the media destination when there is no session.|
|Position|Hide if duration is zero. Clamp position to duration. Show m:ss or H:mm:ss for long tracks. Use a seek slider only when supported, committing on release. Otherwise show a 6-high read-only bar.|
|Volume|Tap the output row to choose audio output. Set 0–100 in whole percentages using the slider. Keep the 88-wide Mute/Unmute key separate.|
|Media apps|Show installed supported personal players in 53-high rows with 34 icons. Mark Current. Include up to five custom player actions.|
|Sleep timer|Offer 15/25/30 and 45/60/90 minutes. Persist a deadline, show rounded-up remaining minutes and let the user cancel. Pause the current player if the callback is less than five minutes late, then clear the deadline. A late wake beyond that window only resets.|

### Notification tray

The footer reads Allow access, All clear or a new count. Minimal mode shows a chevron. Opening it resets selection and filter. Without permission offer the Android access screen. Otherwise show All / Chats / Alerts / Other, Manage notifications and up to 50 recent entries. Use the Android count for the total. An empty filter reads Nothing here.

Each 66-high radius-16 row carries an optional 27 icon, title, app and text preview, plus age. Reply-capable or recognized messaging apps are Chats first. Alarm, calendar, security, battery, banking, automation and urgent keyword matches are Alerts. Other catches the rest.

Tap a row for details with Back, up to three heading lines and five body lines. Actions are Open, up to two non-reply actions, Snooze 1h and Dismiss where clearable. Hold a clearable list row to dismiss it directly. Manage offers Snooze all 1h and Clear all when nonempty, plus Unsnooze all and Settings. Inline replies belong to Dash and Controls.

**Source** · Fourth face lines 243–427 define player and artwork, 428–537 notifications and sleep, 553–622 tint, sliders and footer.

<a id="fetch"></a>

## 08 · Fetch

The left widget is a compact terminal-style system report. Use a monospaced face with lavender labels and bright values. Tap anywhere on the tile to open a scrollable report with a close control.

![Saved 3×3 tile · 517 × 537 px](visuals/fetch-tile.png)

*PNG · Saved 3×3 tile · 517 × 537 px*

![Saved expanded screen · 1080 × 2354 px](visuals/fetch.png)

*PNG · Saved expanded screen · 1080 × 2354 px*

### Tile construction

Start with a 28 logo beside an 11 bold `user@host` and six 10 × 5 color chips, separated by 2. Show Arch for the Linux guest, the alternate Omarchy mark where identified, or an Android head without Linux. Leave 3 after the header. Stack 10 single-line rows with vertical gap 1. Each row reserves 56 for the accent key and 6 before the expanding value. Allow truncation of the value.

At full size use OS, host, kernel, uptime, packages, shell or display, theme, CPU, memory, disk and battery in that order. Shorten kernel at the first hyphen. Include CPU core count only if the combined chip string fits 19 characters. Show used / total and rounded percent for storage and memory.

|Available size|Visible changes, applied together|
|---|---|
|Width ≥170, height <190|Hide shell/display, theme and CPU.|
|Width ≥170, height <150|Also hide host, kernel and packages.|
|Width ≥170, height <110|Also hide OS and uptime. Keep the header and three resource rows.|
|Width <170|Use percentages for all three resources. At height ≥110 add uptime in its largest unit and package or app count. At ≥190 also show CPU cores.|

### Expanded report

Use a scroll column with gap 6. Enlarge logo to 72, use 16 horizontal gap and an 18 bold identity above launcher version, theme and a two-by-eight palette of 18 × 9 swatches. Use thin rules under accent headings. Align 13 rows at key width 110 with meters indented 116 under values.

1. **Phone or device** shows host, Android and SDK when applicable, security patch, build, full kernel, uptime, locale and time zone.
2. **Hardware** lists chip, cores, ABI, maximum speed if known, optional GPU and display. Show memory, optional swap and storage usage bars. Turn memory/swap red above 85% and storage above 90% after rounding.
3. **Battery** shows level, status, plug and progress. Red at ≤15%, yellow through 30%, green above. Include temperature, voltage, health, cycles and chemistry as available. Unknown health gets a text fallback.
4. **Launcher** lists version, theme and app count. **Linux** lists OS, optional window manager, packages and explicit count, shell and last upgrade. Fastfetch opens a terminal with an installation hint if absent. Without Linux, show the explanatory text and Install Linux action.

Use Android device and battery sources. Read system every 5 s. Prefer native Linux details, falling back to the optional Arch command every 5 minutes. This widget has no persisted controls. Use 3×3 by default, 2×2 minimum.

**Source** · `market-simonschubert-fetch.owl` v1.16, lines 229–272 for data and breakpoints, 274–394 for components and tile, then the `screen` block.

<a id="weather"></a>

## 09 · Today weather widget

The right widget puts the date first and current weather below a divider. Keep the date available through loading and network failure. Tapping anywhere opens a detailed weather report, including when no forecast is available.

![Saved 3×3 tile · weather loading](visuals/loading.png)

*PNG · Saved 3×3 tile · weather loading*

![Loaded tile · example values](visuals/weather-tile.svg)

*SVG · Loaded tile · example values*

![Expanded report · sample city](visuals/weather.svg)

*SVG · Expanded report · sample city*

### Tile hierarchy

Use 3×3 by default, 2×2 minimum. Give the large day number width 60 beside a lower-case weekday in accent and muted month/year. Separate groups with flexible space, 1-high rules at 25% muted and 8 below each rule.

The current row uses a 32 weather glyph in width 26, 28 cyan temperature in width 68 and right-aligned description above high/low. Below, show feels-like temperature and area on one muted line. End with the next two weekdays, noon icons and highs/lows, then sunrise and sunset in 24-hour time. Use day-specific dates across midnight. Clear and partly cloudy use yellow sun or blue moon. Other conditions use foreground.

|Condition|Behavior|
|---|---|
|Height <200 or width <170|Switch to a one-line 20 day number in width 28 plus weekday. Include month only when width ≥170.|
|Height <150|Remove next two days and the sun times.|
|Width <170|Omit the right-hand condition and range, as well as sun times. Keep feels-like and the two future days if height allows.|
|No current reading|Show weather… while the response is null, weather offline for a returned response without current conditions. Preserve city entry in the screen.|

### City, permission and units

The clock updates every minute. Persist trimmed city on submit and refresh. A typed city takes precedence. Blank restores automatic choice. Wait for the location source to initialize. Use an available position rounded to two decimals or an empty location for the weather service’s IP estimate. Request Android location access only when the user taps Use my location on the expanded screen.

Request wttr.in JSON every 30 minutes with a 10-second timeout. Encode special characters in city input. Pull down on the loaded report to refresh. Default to Fahrenheit for the United States, Liberia or Myanmar including the alternate country names in source. Tap the large temperature to persist the other unit. Update temperature, wind, precipitation, pressure and visibility together. Clearing the city leaves a manual unit selection intact.

### Expanded report

Keep the city input and optional permission link above the scrolling content. Use 14 vertical gaps. Place a 64 glyph in an 80-wide column beside a 44 temperature, description and a muted detail line. Below a rule use a two-column grid, gap 8, with 1-dp outlines, 10 × 8 padding and 22 icons. Order wind, humidity, rain today, UV index, pressure and visibility. Rain combines maximum daily probability and current precipitation. UV changes at 3 and 6.

**24 hours** · Combine today and tomorrow in three-hour samples with hour > current hour − 3. Keep eight. Show now for the current bucket, then wrapped hours and weather icons. For the 84-high chart use x = (i + 0.5) × width / count and y = 22 + 26 × (max − temperature) / max(range, 1). Draw a 2-dp line, radius-3 dots, labels 13 above and 20 × 4 rain bars below. Highlight rain labels from 30%.

**Three days** · Use the same minimum and maximum across all rows. Place date, noon glyph, highest rain chance, low, a 6-high cyan-to-orange range bar and high. Give the segment at least 6 width even with equal temperatures. Finish with paired sunrise/sunset cards, moon phase and illumination, then an external yr.no link for the resolved forecast coordinates.

**Source** · `market-simonschubert-today.owl` v1.16, lines 389–439 for state and transforms, 441–551 for the tile and stat cards, then `screen` through 686. The first 388 lines include the localized strings and weather descriptions.

<a id="dash"></a>

## 10 · Dash and Controls

Swipe down to open Dash. Controls is the installed alternative. Both surface Android notifications directly and have an inline reply flow. Media uses its own detail tray.

![Dash · active swipe-down panel](visuals/dash.svg)

*SVG · Dash · active swipe-down panel*

![Controls · alternate panel](visuals/controls.svg)

*SVG · Controls · alternate panel*

### Dash

Use Inter and Material Icons Round, opacity 0.97, horizontal padding 16, vertical padding 12 and gap 12. Portrait is a single scrolling column. Landscape gives header and controls one scroll column and notifications another. Start each group 24 above its resting position. Reveal at 0, 80 and 160 ms with 300 ms fade and spring(0.75, 220). Target 60 fps for 1.2 s then 10. Replay after a clock gap above 2 s.

The radius-30 header holds a 44 maker initial, greeting at 20/600, maker and uptime at 12, and launcher settings. Switch greeting at 05:00, noon and 18:00, with Good night from midnight to 05:00. The radius-28 controls card has padding 12, two columns and gap 8. Use radius 22, 22 icons, a 14/600 label and 12 sublabel. Active tiles invert text onto accent. Animate color for 200 ms and compress actionable keys to 95% while pressed.

|Control|Action|
|---|---|
|Flashlight|Show only when supported. Tap for haptic toggle.|
|Media|Mute or unmute. Slider below the grid sets volume on release.|
|Do not disturb|Status only in Dash. It has no tap handler.|
|Updates|Read the count hourly. Tap opens a terminal running the system update command. Mock this during UI tests.|
|Monitor and Theme|Launch the phone btop helper in a terminal or open launcher style.|

### Notification gestures

Offer access when unavailable, otherwise show a count and Clear all when clearable entries exist. Each card has an icon, title, body, age and wrapping action chips. Show a disclosure chevron for body length above 60 or title length above 28. Toggle expansion per item and rotate the chevron 180°. Tap the row to open. Invoke a regular action directly. A reply chip toggles the inline field. Submit sends the reply and collapses the field.

Only clearable rows respond to long-press dismissal or horizontal swipe. Commit when absolute distance exceeds one third of screen width or velocity exceeds 1,000 dp/s in the same direction as displacement. Otherwise reset the offset.

### Controls alternative

Use a terminal-style heading, gear with update dot, rectangular panels, outlined/filled toggle dots and bracketed text actions. Torch, DND and sound all toggle here. Hold torch for supported brightness in 5% steps. Hold DND for off, priority only, alarms only or total silence. Volume changes live in hardware steps. Show media artwork and transport controls when available and the next alarm with relative time. Artwork opens the player and the alarm opens its app.

Keep notification rows compact with the app at left and action text below. Use the same dismissal threshold. Provide access, inline replies, one-hour bulk snooze, a persisted unsnooze countdown and clear. Target 30 fps or 15 under Android saver.

**Source** · `dash-panel.owl` lines 22–145 for motion and keys, 146–377 for notifications and layout. `controls.owl` lines 31–100 and 118–415 define the alternative.

<a id="drawer"></a>

## 11 · Drawer, key bar and recents

Swipe up to open the categorized app drawer. The terminal key bar appears above the software keyboard while typing in a terminal. The stock-style recent-app strip is installed but disabled by this home configuration.

![Drawer · sample categories and icons](visuals/drawer.svg)

*SVG · Drawer · sample categories and icons*

![Terminal keys · two-row layout](visuals/keybar.svg)

*SVG · Terminal keys · two-row layout*

![Recent apps · optional strip](visuals/strip.svg)

*SVG · Recent apps · optional strip*

### App drawer

Place a 44 settings gear at upper right with a red update dot when needed. Show Personal and Work tabs when a work profile exists. Keep the prompt at the bottom. The personal list uses two independent stacks in one scroll view, gap 6. Each glass card has a tinted marker, a 14/600 title, count, and icon grid with 48 icons and 12 single-line labels. Use initials when artwork is missing and tint silhouettes in monochrome mode.

Calculate `cols = max(6, floor((screenWidth − 24) / 64))` and `half = max(3, floor(cols / 2))`. Build categories from the ordered config, then Other for unmatched Android apps and additional sections. Append each card to the shorter stack, breaking ties left. Estimate height as `40 + 72 × ceil(max(count,1)/half)`. Hide empty categories except a Linux installation offer. Favorites live in the dock folders. The work tab uses full-width rows with pause/resume.

Tap to launch, hold for haptic feedback and a popup of shortcuts and supported app actions. The plus beside a shortcut pins it. Commands depend on the entry and may include pin, info, uninstall, remove, edit, voice or share. Keep the store entry and launcher settings distinct.

Typing a trimmed query replaces categories with ranked hits across apps. A strong top match starts selected, otherwise select the agent row at −1. Up or Tab increases the index, the reverse key decreases it. Clamp to the list. Typing resets the manual pick. Enter opens a chosen hit, or asks the agent with the prompt when Linux is present. Empty Enter does nothing. Tapping the agent row routes to Linux setup, agent setup or the selected agent.

### Terminal key bar

Use two 40-high rows, nine equal cells each, 3 padding around keys and inner frame, 14 mono text, 20 icons and key radius 8 × corner scale. The first row contains Esc, slash, minus, Home, Up, End, Page Up, Copy and pipe. The second holds Tab, Ctrl, Alt, Left, Down, Right, Page Down, Paste and Photos.

When width ≥720 and height <500 sort by the source `at` field and use one row. Send plain keys on press, give one light haptic and invert the active key until release. Arrows and page keys repeat. Tap Ctrl or Alt for a one-shot 2-dp outline. Hold for locked fill. Copy sends Ctrl+Insert, paste Shift+Insert, and Photos invokes the image picker.

### Recent strip

When enabled, reserve 56 even when empty. Scroll horizontally above the prompt in portrait or vertically beside the grid in landscape. Use 48 targets and 40 icons with initials or monochrome fallbacks. Dim paused work apps to 40%. Tap to open and resume if needed. Hold for the drawer-style shortcut menu. Bare mode removes the glass, frost and outline.

**Source** · `drawer.owl` lines 135–224, 248–300 and 322–489. `keybar.owl` lines 38–167. `strip.owl` lines 33–147.

<a id="ambience"></a>

## 12 · Optional wallpapers

Four wallpaper files are present. Neither wallpaper key in the saved style selects one of these animations. They are separate from the four home faces and have no touch controls. Use the supplied shader listings for exact drawing code. All four use zero animation fps in Android battery saver.

|File stem|Visual behavior|Normal rate|
|---|---|---|
|wallpaper-aurora|Three folding curtains of themed light. Tilt shifts layers. Fade in daylight, intensify at night, rise on charge and ripple with playback.|20 fps|
|wallpaper-digital-eye|A white and red eye in falling digits on black. Center at 50% width and 46% height, or 40% height when wide. Wander every 1–4 s, blink over 180 ms and sometimes double-blink. Preserve daniil43ru and JetBrains Mono credits.|20 fps|
|wallpaper-horizon|Layered pixel mountains. Sun travels from 06:00 to 18:00, then moon and stars appear. Ease the ridges toward horizontal tilt for depth.|12 fps|
|wallpaper-jellyfish|Glowing translucent bell, trailing tentacles and smaller distant forms. Tilt leans the scene. Fade overhead light from 18:30 to 22:00. Charging adds moving sparks and playback increases motion.|20 fps|

The launcher must be selected as Android’s wallpaper by the device owner for a live background to appear. The guide leaves the current selection intact.

<a id="interfaces"></a>

## 13 · Data and dependencies

Build with sample providers first. Keep reading state, rendering and sending an action separate. The file `fixtures.json` in the archive provides synthetic inputs for common states. Bind by source name and replace the example times with the test clock where necessary.

### Environment

The launcher runs Owl on Android. Optional Linux commands use Arch Linux ARM in proot. Do not depend on systemd, cron or a background service. Keep permission prompts behind user actions. Render unavailable states for missing capabilities.

|Feature|Provider and timing|Implementation notes|
|---|---|---|
|Shared|`guide-prefs.json` plus `guide-action`|Use atomic preference writes with increasing rev. Push stylePush to the other three pages and keep the saved file as the restart source.|
|Apps|`android.drawer`, `android.apps`, `android.recent`, `android.agents`|Map sample folder/category keys to the target device. Substitute unavailable camera, browser and search activities.|
|Bedroom|`guide-room status` every 6 s, timeout 15 s|Both views use one object. Saver in flat idle mode can reuse a successful result below 30 s old. Bypass cache on command, view switch or a gap above 6 s. `ha-room weather` runs every 10 min.|
|Photos|`immich-frame` and a local index|Return configured, ok, err and items with id, local file, date, memory, optional city/country and fav. Keep service secrets and personal photo files outside the handoff.|
|Devices|`ha-room` and `guide-room`|Translate symbolic device IDs to the target home automation. Return ready flags, on states, room, humidity, mood, AC and PC details. Guide-room also supplies power history and the reviewed bedtime operation.|
|Planner|`android.calendar`, `android.alarm`, `android.airpods`, `guide-action tasks`|Clock every 5 s. Tasks poll every 10 min with 120 s timeout. Read the authorized vault through the folder bridge. Reuse a cache under 8 min old and flag stale data if refresh fails.|
|Face weather|`android.location`, wttr.in and Open-Meteo|Use device position to two decimals, else saved home-city fallback or IP. Refresh both feeds every 30 min, timeout 15 s. Use hourly external temperatures or wttr steps. Room history every 10 min via `ha-room-temp`, retry after 1 min on failure.|
|Face units|`android.system` every hour|Use locale region US, LR, MM, BS, BZ, KY, PW, FM or MH for °F. Convert indoor and outdoor Celsius consistently. Other locales use °C.|
|Workspace|Agent list and optional session adapters|Live Claude status every 25 s, Claude history every 60 s, Codex summary every 45 s via sessions.py. Usage every 10 min and plan every 30 min. Supply readings through approved local integrations. Keep private login files out of exports.|
|Workspace tools|`guide-github`, `guide-action note` and `claude-remote`|Fetch public activity on demand, cache successful response for 15 min. Write notes only on explicit Save. Remote control starts only from its dedicated action.|
|Media and panels|`android.media`, `android.volume`, `android.notifications`, `android.modes`|Use events for player and device state. Read only capabilities the OS provides. Dash uses `pacman-updates-count` and `btop-phone`. Missing notification access has its own view.|

### Files and build order

1. In the archive, read `settings/layout.toml`, `settings/style.toml` and `settings/guide-prefs.json` together. The active widget directory on the phone is `~/.config/omalauncher/widgets`. The host layout belongs in its sibling `home` directory and launcher styling in `style`.
2. Start with the two grid tiles and their screens. Match their default density before checking short, narrow and 2×2. Then create the shared shell, the four faces in order and their trays. Test the room separately before connecting any device controls.
3. The original setup generates the custom faces from `~/.local/share/omalauncher-room/home`. Edit `shared.inc`, `tray.inc` and house/today/studio/media fragments there. `gen.py` slices fixed base files by line. The first face additionally merges the room built from `room.py` and `face.tmpl.owl` via `merge.py`. Direct edits to generated faces can be lost.
4. On that original setup, `bash install 1 2 3 4` in the generator’s home folder regenerates and replaces the four live faces. It is an installation action. The archive contains reference listings only. For a fresh implementation, use the listed UI and data contracts, rebuild the adapters and test in an isolated profile before deploying.
5. Verify installed candidates with `owl-check <file.owl>`, inspect the reported tile and screen PNGs, then check launcher layout and style error files. `size` is initial placement. Once on home the layout file governs the actual rectangle.

### Snapshot evidence

All 15 visible top-level Owl files matched launcher compile records marked OK. The saved diagnostics report half-rate drawing on Bedroom and Today face, and month/year translation fallbacks plus a city URL review warning on the Today widget. For a new implementation use the launcher’s encoding helper for dynamic location values. Do not mistake these stored results for a live interaction test.

<a id="qa"></a>

## 14 · Reproduction checklist

Use mock actions that record intent without controlling real devices, sending replies, opening private sessions or starting package updates. Compare the rendered hierarchy before connecting live sources.

|Test|Expected result|
|---|---|
|Launch and navigation|Home lands on Today. Bedroom is one swipe away to the left in page order. Workspace, Media and the paired grid follow to the right. No extra 3D page.|
|Layout stress|At 1080 × 2354 px compare the tile captures at 517 × 537. Repeat in landscape with large text and an open keyboard. Footer and Close stay reachable. Long labels truncate where specified.|
|Shared state|Change palettes twice rapidly. Newest revision wins across all faces and survives restart. Dismiss a folder, then reopen Style. No stale folder content remains.|
|Distraction-free|Single Shortcuts key. No task summary, agent cards or fishbowl. Secondary views and transport still work. Android saver remains effective when the Guide saver is off.|
|Bedroom offline|Keep the photo state independent, show Offline and dim unavailable devices. No command on disabled tiles. In the online fixture one tap sends one toggle, then a status read.|
|PC and Bedtime|Automatic expiry, OS change and Cancel clear unsafe pending actions. Keep-only routine cannot run. Review precedes the separate final tap. A partial failure stays visible.|
|3D room|Horizontal drag rotates. Vertical swipes can reach launcher panels. First tap zooms, second near a target opens the matching card. Test photo change, back, view persistence and AC bounds.|
|Planner|Check midnight, an ongoing meeting, no permission, empty list, stale tasks and a missing pin. Pin then cycle. Select a month beyond the loaded range and confirm limited coverage is stated.|
|Workspace|Use 0%, 90% and missing primary readings. Confirm used versus remaining. Stop a focus timer and let another expire. A failed note save keeps the draft.|
|Media|Test no permission, no track, long title, missing art, seekable and read-only tracks. Drag seek once and release. Check timer cancellation and an expiry six minutes late.|
|Notifications|Tap in Media shows details. Tap in Dash opens the notification. Insufficient swipe springs back. Protected notices resist dismissal. Reply appears only when supported.|
|Fetch|Compare widths 169 and 170 and heights 109/110, 149/150 and 189/190. Check Linux absent, battery at 15/16 and 30/31, memory 85/86 and storage 90/91.|
|Today tile|Compare widths 169/170 and heights 149/150 and 199/200. Submit a city containing a space, clear it, deny location and switch °C/°F. Verify identical temperatures produce a valid flat plot.|
|Launcher|Drawer search selects a strong match. Check the agent row with no match. Verify modifier outline and locked fill, key repeat and the wide single-row layout.|

The checklist describes acceptance criteria for the next implementation. Visual references were checked against local previews and files. No device control, account action, live message or installation was triggered for this documentation.

<a id="examples"></a>

## 15 · Bundled widget examples

The launcher also provides 34 widget examples outside the active home layout. These summaries describe their source, with no live installation or render implied. The archive’s `examples` folder has the complete listings. Match the file stem below to its `.owl.txt` copy. Demo apps, sample faces, removed widgets and hidden stock backups are outside this list.

### Time, utilities and personal tools

|File stem|Default|Layout and behavior|
|---|---|---|
|10-clock|6×3|Large accent HH:mm, full date and muted theme. The internal clock ticks each second. Tap for themes.|
|46-browser|6×4|Back, forward, reload, page title and transient progress sit above a WebView. Load the fixed HTTPS page at 0.9 zoom with JavaScript off.|
|47-lock|6×3|A Draw/Done key sits above a shaded canvas. Drawing locks launcher gestures. Each tap adds a radius-6 dot. Done or Back releases the lock.|
|50-weather|6×2|Muted weather header, cyan temperature and description, then place. Fetch two wttr.in strings every 30 minutes. Tap opens the service.|
|85-quick|6×2|Next alarm and device modes with a torch key when supported. Tap the alarm icon for the clock or the torch to toggle.|
|86-whats-new|3×2|Latest release summary. Tap to read the scrolling changelog, pull to refresh or open GitHub.|
|87-breathe|3×3|A circle expands, holds and contracts with phase and countdown. Tap to start or stop a roughly two-minute cycle. Tap the idle pattern to change it.|
|88-notes|3×4|Input above a scroll list. Submit nonempty text at the top and retain 50 notes. Tapping an entry removes it immediately.|
|89-lava|3×3|A pixelated lamp uses a shader for glowing blobs. Tap to cycle four persistent color pairs.|
|90-analog-clock|3×3|Circular dial, twelve ticks with emphasized quarters and three moving hands. Scale to the smaller dimension and update each second.|
|91-focus|3×3|Countdown ring and Start/Stop. Default 25 minutes, adjust by five from 5 to 60. Persist duration and deadline. Notify at expiry.|
|92-aurora|6×3|Large centered omarchy text over moving accent and magenta shader waves. Surface fallback, 30 fps or 15 in saver.|
|calendar|6×3|Permission action before access, then a calendar heading and upcoming entries. Tap the heading for the calendar or an entry for its details.|

### Diagnostics and agent tools

|File stem|Default|Layout and behavior|
|---|---|---|
|20-system|3×4|Memory percent, spring meter, used/total and 40-sample green area chart. Above 85% goes red. Tap for btop.|
|30-disk|3×2|Disk usage, yellow bar turning red above 90% and free bytes. Tap for the interactive disk analyzer.|
|40-battery|3×2|Ring beside battery percent and status. Read each minute. Red below 20%.|
|60-agents|3×5|A button for each installed coding agent. Tap to launch it or Manage to choose settings.|
|65-ai-bar|6×2|Eight recent or matching icons above an agent selector and input. Submit a prefix match to open the best hit, otherwise ask the selected agent.|
|70-processes|3×5|Six memory-heavy processes with names, right-aligned bytes and 2-high bars relative to the largest. Update every 10 s. Tap for btop.|
|75-live-price|3×2|BTC price, red/green connection dot and 80-point area chart. Coinbase WebSocket messages drive the display. Handle connecting and error states.|
|80-system-info|6×3|Compact Arch Linux ARM label with kernel, package count and uptime. Tap for fastfetch.|
|93-latency|6×2|Target and latest milliseconds or offline above a cyan 60-point chart. Stream network latency readings.|
|94-scripts|6×3|Each row shows the first result from a local script, optionally colored. Row tap runs the script in a terminal. Background tap lists the directory.|
|95-updates|3×3|Pending count and up to four names, loading, offline or up to date. Tap starts the terminal system upgrade flow.|
|96-ai-usage|6×3|Provider token totals for the UTC day, sessions, running indicators and hourly history. Reads local session data. Tap opens agent settings.|

### Audio, notifications and sensors

|File stem|Default|Layout and behavior|
|---|---|---|
|97-now-playing|6×2|Album art, player, metadata, transport and progress. Stack on tall layouts. Animate the equalizer while playing. Seek on release when allowed. Tap the tile for the player.|
|98-notifications|6×4|Access button or a list of notification rows. Tap to open, use the small × to dismiss an eligible entry.|
|99-volume|6×1|A horizontal live slider follows hardware volume steps. The end button toggles mute.|
|airpods|6×2|Accessory name, mode and available battery bars. Keep last-known values during disconnection. Tap for permission or a detailed screen with supported listening options.|
|barometer|3×2|Pressure in hPa with rising, falling or steady trend over three hours. Show available light, temperature and humidity. Include missing-sensor state.|
|compass|3×3|Rotating dial, degrees and eight-way bearing. Provide finding-north, unavailable and figure-eight calibration prompts.|
|messages|6×4|The sample describes thread and compose views. This Play build cannot read SMS. Only a handoff to the messaging app for composition is available.|
|pedometer|3×2|Allow access or show today’s count and progress ring. Tap goal to cycle 4,000 to 12,000 by 2,000. Handle an absent step counter.|
|shake-dice|3×2|Two dice in a row. Shake the phone or tap to roll both using values from one to six.|
