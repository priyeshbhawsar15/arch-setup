  // The relay may only request a PAM conversation while the field is idle.
  // Only greetd's successful onReadyToLaunch can start the desktop.
  Socket {
    id: deskApprove
    path: "/run/desk-approve/screen"
    connected: true
    parser: SplitParser {
      onRead: function(line) {
        if (root.phase !== "password" || root.password.text.length || !/^[0-9]{8}$/.test(line)) return
        root.pending = "phone" + line
        root.phase = "progress"
        fakeProgress.restart()
        Greetd.createSession(root.user)
      }
    }
  }

  Timer {
    interval: 5000
    running: !deskApprove.connected
    repeat: true
    onTriggered: deskApprove.connected = true
  }
