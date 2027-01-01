-- Personal Quattro binding overrides.

o.bind("ALT + H", "Focus on left window", hl.dsp.focus({ direction = "l" }))
o.bind("ALT + J", "Focus on below window", hl.dsp.focus({ direction = "d" }))
o.bind("ALT + K", "Focus on above window", hl.dsp.focus({ direction = "u" }))
o.bind("ALT + L", "Focus on right window", hl.dsp.focus({ direction = "r" }))

o.bind("CTRL + ALT + J", "Previous window in group", hl.dsp.group.prev())
o.bind("CTRL + ALT + L", "Next window in group", hl.dsp.group.next())

-- Quattro uses these keys for Music and Omawrite; retain the previous custom actions.
hl.unbind("SUPER + SHIFT + M")
o.bind("SUPER + SHIFT + M", "Toggle single/multi monitor mode", "~/.config/hypr/scripts/monitor-mode-toggle.sh")
hl.unbind("SUPER + SHIFT + W")
o.bind("SUPER + SHIFT + W", "Typora", "uwsm-app -- typora --enable-wayland-ime")

-- Wallpaper Controller plugin shortcuts. These keys had no active Omarchy binding.
hl.unbind("SUPER + ALT + W")
o.bind("SUPER + ALT + W", "Open Wallpaper Controller", "omarchy-shell shell summon priyesh.wallpaper-controller")
hl.unbind("SUPER + SHIFT + R")
o.bind("SUPER + SHIFT + R", "Next wallpaper", "wallpaper-controller cycle")
hl.unbind("SUPER + ALT + Q")
o.bind("SUPER + ALT + Q", "Stop wallpaper", "wallpaper-controller stop")

o.bind("SUPER + CTRL + SHIFT + F", "Toggle window span across portrait displays", "~/.config/hypr/scripts/window-span-dp6-dp4-toggle.sh")

-- Hyprland files a focused pinned window under the focused monitor's workspace,
-- so switching workspace on the main monitor drags a spanned window there. Put
-- it back until the shortcut ends the span (the script owns the tag).
do
  local displaced = {}

  local function is_spanned(window)
    if not window.pinned then return false end
    for _, tag in ipairs(window.tags or {}) do
      if tag == "window-span" then return true end
    end
    return false
  end

  local function overlaps(box, monitor)
    local width, height = monitor.width / monitor.scale, monitor.height / monitor.scale
    if monitor.transform % 2 == 1 then width, height = height, width end
    return box.x < monitor.x + width and box.x + box.w > monitor.x
      and box.y < monitor.y + height and box.y + box.h > monitor.y
  end

  local function restore()
    for address, box in pairs(displaced) do
      displaced[address] = nil
      local target = "address:" .. address
      local window = hl.get_window(target)
      local connected = false
      for _, monitor in ipairs(hl.get_monitors()) do
        connected = connected or overlaps(box, monitor)
      end
      if window and is_spanned(window) and connected then
        hl.dispatch(hl.dsp.window.resize({ window = target, x = box.w, y = box.h, relative = false }))
        hl.dispatch(hl.dsp.window.move({ window = target, x = box.x, y = box.y, relative = false }))
      end
    end
  end

  -- This fires before the window lands, while its span geometry is still readable.
  hl.on("window.move_to_workspace", function(window, workspace)
    if not (window and workspace and workspace.monitor) or not is_spanned(window) then return end
    local box = { x = window.at.x, y = window.at.y, w = window.size.x, h = window.size.y }
    if overlaps(box, workspace.monitor) then return end
    displaced[window.address] = displaced[window.address] or box
    hl.timer(restore, { timeout = 1, type = "oneshot" })
  end)
end

-- Cycle top bar visibility mode (Always show -> Auto-hide -> Disabled)
hl.unbind("SUPER + SHIFT + SPACE")
o.bind("SUPER + SHIFT + SPACE", "Cycle top bar visibility mode", "~/.config/hypr/scripts/bar-visibility-mode-toggle.sh")

-- Game display switch (install-steam.sh): next game launches in 4K HDR on the
-- main monitor or 1080p SDR on the Sunshine stream monitor.
o.bind("SUPER + CTRL + G", "Toggle game display 4K HDR / 1080p stream", "game-display toggle")

hl.bind("CTRL + SHIFT + 2", hl.dsp.global("com.t3tools.T3Code:capture-window"))

-- Room ambilight (install-hyperhdr.sh). Bound only while its helper is installed,
-- so `install-hyperhdr.sh --remove` also retires these keys.
do
  local helper = io.open(os.getenv("HOME") .. "/.local/bin/ambilight", "r")
  if helper then
    helper:close()
    o.bind("SUPER + ALT + A", "Ambilight: toggle spatial / screen-average mapping", "ambilight mapping toggle")
    o.bind("SUPER + CTRL + ALT + A", "Ambilight: cycle profile auto/movie/game/work/off", "ambilight profile cycle")
  end
end

-- Dictation keys from before Alt + Space and Right Alt became the defaults.
-- Remove these lines to give the keys back to applications.
if o.dictation_installed and o.dictation_installed() then
  o.bind("SUPER + CTRL + X", "Toggle dictation", "omarchy-dictation toggle")
  o.bind_hold("F9", "Start dictation (push-to-talk)", "omarchy-dictation start", "Stop dictation (push-to-talk)", "omarchy-dictation stop")
end
