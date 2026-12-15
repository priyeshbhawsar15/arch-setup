// Managed by arch-setups/install-greeter-idle.sh
import Quickshell
import Quickshell.Wayland

ShellRoot {
    IdleMonitor {
        timeout: 180
        respectInhibitors: false
        onIsIdleChanged: {
            const action = isIdle ? "disable" : "enable"
            Quickshell.execDetached(["hyprctl", "dispatch", 'hl.dsp.dpms({ action = "' + action + '" })'])
        }
    }
}
