import QtQuick
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Templates as T
import Qt.labs.platform as Native

Window {
    id: win
    property string page: "home"
    property string folder: ""
    property bool leaving: false
    property bool wasRecording: false
    readonly property bool mac: Qt.platform.os === "osx"
    readonly property bool slim: hush.settings.slim
    readonly property bool off: !!hush.recording.off
    // A small laptop screen (1366 x 768 at 125%) has about 1090 x 560 left beside the taskbar.
    readonly property var desk: Qt.application.screens[0]
    width: Math.max(minimumWidth, Math.min(1220, desk.width - 40)); height: Math.max(minimumHeight, Math.min(800, desk.height - 100))
    minimumWidth: 940; minimumHeight: 540
    visible: false
    title: "Hush"
    color: Theme.room
    // Hush draws its own frame on Windows and macOS. The window stays native, so shadow, snapping and resizing work as usual.
    flags: Qt.platform.os === "linux" ? Qt.Window : Qt.Window | Qt.ExpandedClientAreaHint | Qt.NoTitleBarBackgroundHint | (mac ? 0 : Qt.CustomizeWindowHint)
    function go(name, inFolder) {
        folder = inFolder || ""
        if (name === "meetings") hush.showFolder(folder)
        if (name === "ask") { hush.setScope(folder ? "folder:" + folder : "*"); ask.focusField() }
        page = name
    }
    // The way back and forward -----------------------------------------------
    property var trail: []
    property var undone: []          // pages left with back, nearest last
    property var here: ({ page: "home", folder: "", uid: "" })
    readonly property var behind: { hush.changes; hush.recording; return trail.filter(there) }
    readonly property var ahead: { hush.changes; hush.recording; return undone.filter(there) }
    readonly property string behindName: nameOf(behind[behind.length - 1])
    readonly property string aheadName: nameOf(ahead[ahead.length - 1])
    function there(p) { return p.page !== "setup" && (p.page !== "record" || hush.recording.on) && (!p.uid || hush.exists(p.uid)) }
    function nameOf(p) { return !p ? "" : p.page === "home" ? hush.t.home : p.page === "tasks" ? hush.t.tasks : p.page === "ask" ? hush.t.ask_all : p.page === "settings" ? hush.t.settings : p.page === "record" ? hush.t.recording : p.page === "meetings" ? (p.folder === "::bin" ? hush.t.bin : p.folder || hush.t.all_meetings) : hush.titleOf(p.uid) }
    function note() {
        const now = { page: page, folder: page === "meetings" || page === "ask" ? folder : "", uid: page === "meeting" ? hush.meeting.id || "" : "" }
        if (now.page === here.page && now.folder === here.folder && now.uid === here.uid) return
        trail = trail.concat([here]).slice(-50)
        undone = []
        here = now
    }
    function visit(p) { here = p; if (p.uid) hush.open(p.uid); else go(p.page, p.folder) }
    function back() {
        if (!behind.length) return
        const to = behind[behind.length - 1]
        undone = ahead.concat([here]); trail = behind.slice(0, -1); visit(to)
    }
    function next() {
        if (!ahead.length) return
        const to = ahead[ahead.length - 1]
        trail = behind.concat([here]); undone = ahead.slice(0, -1); visit(to)
    }
    onFolderChanged: Qt.callLater(note)
    function full() { visibility === Window.Maximized ? showNormal() : showMaximized() }
    onPageChanged: { command.close(); if (!Theme.still) arrive.restart(); Qt.callLater(note) }
    onActiveChanged: if (active) hush.refresh()
    Component.onCompleted: { restorePlace(); if (!hush.setup.ready && !hush.settings.setup_seen) page = "setup" }
    onClosing: e => {
        keepPlace()
        meetingView.settle()
        if (hush.settings.resident && hush.settings.background && !leaving) {
            e.accepted = false
            win.hide()
            if (!hush.settings.told_tray) { hush.set("told_tray", true); tray.showMessage("Hush", hush.t.background_told) }
        } else if (hush.recording.on && !leaving) { e.accepted = false; win.show(); close_.open() }
        else { hush.shutdown(); Qt.exit(0) }          // quit() would ask this window again
    }
    function quit() { leaving = !hush.recording.on; if (hush.recording.on) { forward(); close_.open() } else win.close() }
    function forward() { if (visibility === Window.Hidden || visibility === Window.Minimized) wasFull ? win.showMaximized() : win.showNormal(); win.raise(); win.requestActivate() }
    // The window comes back where it was, unless that screen is gone.
    property bool wasFull: false
    onVisibilityChanged: function (now) { if (now === Window.Maximized) wasFull = true; else if (now === Window.Windowed) wasFull = false }
    property var place: ({})
    property bool aim: false          // the restored place is on a screen that exists
    function keepPlace() { if (visibility === Window.Windowed) place = { x: x, y: y, w: width, h: height }; hush.keepPlace(JSON.stringify(Object.assign({}, place, { full: wasFull })), visibility === Window.Windowed) }
    function restorePlace() {
        let p = {}
        try { p = JSON.parse(hush.settings.window || "{}") } catch (e) {}
        place = p
        const s = Qt.application.screens.find(s => p.x + 80 > s.virtualX && p.x < s.virtualX + s.width - 80 && p.y >= s.virtualY - 8 && p.y < s.virtualY + s.height - 80)
        if (s) { width = Math.max(minimumWidth, Math.min(p.w, s.width)); height = Math.max(minimumHeight, Math.min(p.h, s.height)); x = p.x; y = p.y; aim = true }
        wasFull = !!p.full
        if (!startQuiet) wasFull ? win.showMaximized() : win.show()
    }
    Binding { target: Theme; property: "still"; value: lessMotion || hush.settings.calm }
    Binding { target: Theme; property: "mode"; value: hush.settings.appearance }
    Binding { target: Theme; property: "room_"; value: hush.settings.room }
    Binding { target: Theme; property: "hue"; value: hush.settings.hue }
    Binding { target: Theme; property: "line"; value: hush.settings.line }
    Binding { target: Theme; property: "reader"; value: hush.settings.reader }
    Binding { target: Theme; property: "size"; value: hush.settings.size }
    Connections {
        target: hush
        function onMeetingChanged() { Qt.callLater(win.note) }
        function onOpened(uid) { win.page = "meeting"; hush.setScope("") }
        function onShown() { win.forward() }
        function onToast(message) { toast.show(message) }
        function onAlarm(message) { toast.show(message); if (!win.active && tray.visible) { tray.about = ""; tray.showMessage("Hush", message) } }
        function onEnded(uid) { if (win.page === "record") hush.open(uid) }
        function onBinnedOne(uid) { toast.show(hush.t.binned, hush.t.undo, () => hush.restore(uid)) }
        function onReady(uid, title) { if (!win.active && tray.visible) { tray.about = uid; tray.showMessage(hush.t.notes_ready, title) } }
        function onRecordingChanged() { if (hush.recording.on && !win.wasRecording) win.page = "record"; win.wasRecording = hush.recording.on; if (!hush.recording.on && win.page === "record") win.page = "home" }
        function onModelsChanged() { if (win.page === "setup" && hush.setup.ready && !hush.setup.busy) win.go("home") }
    }
    Shortcut { sequence: "Ctrl+K"; onActivated: command.opened ? command.close() : command.open() }
    Shortcut { sequence: "Ctrl+R"; onActivated: hush.recording.on ? win.go("record") : hush.record("", "") }
    Shortcut { sequence: "Ctrl+N"; onActivated: hush.blank() }
    Shortcut { sequence: "Ctrl+F"; onActivated: { if (win.page === "meeting" && hush.segments.length) return meetingView.find(); win.go("meetings"); meetings.focusSearch() } }
    Shortcut { sequence: "Ctrl+O"; onActivated: picker.open() }
    Shortcut { sequence: "Ctrl+B"; onActivated: hush.set("slim", !win.slim) }
    Shortcut { sequence: win.mac ? "Ctrl+[" : "Alt+Left"; onActivated: win.back() }
    Shortcut { sequence: win.mac ? "Ctrl+]" : "Alt+Right"; onActivated: win.next() }
    Shortcut { sequence: "Ctrl+1"; onActivated: win.go("home") }
    Shortcut { sequence: "Ctrl+2"; onActivated: win.go("meetings") }
    Shortcut { sequence: "Ctrl+3"; onActivated: win.go("tasks") }
    Shortcut { sequence: "Ctrl+4"; onActivated: win.go("ask") }
    Shortcut { sequence: "Ctrl+,"; onActivated: win.go("settings") }
    Shortcut { sequence: "Ctrl+M"; enabled: hush.recording.on; onActivated: { win.go("record"); recordView.mark() } }
    Shortcut { sequence: "Ctrl+Shift+O"; enabled: hush.recording.on; onActivated: hush.toggleOffRecord() }
    Shortcut { sequence: "Ctrl+Shift+H"; enabled: hush.recording.on; onActivated: hush.hushBack() }

    // The back and forward buttons of a mouse. This lies on top of everything and lets every other button through.
    MouseArea { anchors.fill: parent; z: 9; acceptedButtons: Qt.BackButton | Qt.ForwardButton; onClicked: m => m.button === Qt.BackButton ? win.back() : win.next() }

    // The frame --------------------------------------------------------------
    Item {
        id: top
        width: parent.width; height: Theme.bar
        // Moving the window belongs to the empty part of the bar. It lies under the controls, so a press that drifts on
        // one of them stays a click: once Windows moves a window, Hush never hears that the button was let go.
        MouseArea {
            anchors.fill: parent
            property point from
            onPressed: m => from = Qt.point(m.x, m.y)
            onPositionChanged: m => { if (pressed && Math.abs(m.x - from.x) + Math.abs(m.y - from.y) > 5) win.startSystemMove() }
            onDoubleClicked: win.full()
        }
        Row {
            x: win.mac ? 84 : 18; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 2; spacing: 10
            Image { source: "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><rect x="8" y="8" width="240" height="240" rx="58" fill="' + Theme.lamp + '"/><path d="M44 128C52 128 54 66 66 66S80 190 93 190 107 88 119 88 131 154 142 154 152 128 164 128H212" fill="none" stroke="' + Theme.lampInk + '" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/></svg>'); sourceSize: Qt.size(48, 48); width: 24; height: 24; anchors.verticalCenter: parent.verticalCenter }
            Label { visible: !win.slim; text: "Hush"; font.pixelSize: 17; font.weight: Font.DemiBold; font.letterSpacing: -0.3; anchors.verticalCenter: parent.verticalCenter }
        }
        Row {
            visible: win.page !== "setup"
            x: Math.max(side.width, win.mac ? 150 : 0) + 4; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 1
            Btn { objectName: "back"; icon_: "back"; enabled: win.behind.length > 0; tip: enabled ? hush.t.back_to.replace("{0}", win.behindName) : ""; Accessible.name: tip || hush.t.back; onClicked: win.back() }
            Btn { objectName: "next"; icon_: "next"; enabled: win.ahead.length > 0; tip: enabled ? hush.t.next_to.replace("{0}", win.aheadName) : ""; Accessible.name: tip || hush.t.next; onClicked: win.next() }
        }
        T.AbstractButton {
            id: seek
            anchors { horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: side.width / 2 - 60; verticalCenter: parent.verticalCenter; verticalCenterOffset: 1 }
            width: Math.min(420, parent.width - side.width - 330); height: 32
            hoverEnabled: true
            focusPolicy: Qt.TabFocus
            Accessible.name: hush.t.command
            onPressed: command.open()
            onClicked: command.open()
            Keys.onReturnPressed: command.open()
            background: Rectangle {
                radius: 16; color: seek.hovered || command.opened ? Theme.lift : Qt.alpha(Theme.lift, Theme.dark ? 0.55 : 0.6)
                border { width: seek.visualFocus ? 2 : 1; color: seek.visualFocus ? Theme.lamp : seek.hovered ? Qt.alpha(Theme.lamp, 0.45) : "transparent" }
                Behavior on color { ColorAnimation { duration: Theme.quick } }
                Behavior on border.color { ColorAnimation { duration: Theme.quick } }
            }
            contentItem: Item {
                Icon { name: "search"; size: 15; tint: seek.hovered ? Theme.lamp : Theme.soft; x: 12; anchors.verticalCenter: parent.verticalCenter }
                Label { x: 34; width: parent.width - 90; text: hush.t.command; color: seek.hovered ? Theme.ink : Theme.soft; font.pixelSize: Theme.px(13); anchors.verticalCenter: parent.verticalCenter }
                Label { anchors { right: parent.right; rightMargin: 13; verticalCenter: parent.verticalCenter } text: win.mac ? "⌘K" : "Ctrl K"; color: Theme.soft; font.pixelSize: Theme.px(12) }
            }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
        }
        Row {
            anchors.right: parent.right
            Btn { anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 1; icon_: Theme.dark ? "sun" : "moon"; tip: Theme.dark ? hush.t.go_day : hush.t.go_night; onClicked: hush.set("appearance", Theme.dark ? "light" : "dark") }
            Item { width: 8; height: 1 }
            WinBtn { visible: !win.mac && Qt.platform.os !== "linux"; shape: "min"; text: hush.t.minimize; onClicked: win.showMinimized() }
            WinBtn { visible: !win.mac && Qt.platform.os !== "linux"; shape: win.visibility === Window.Maximized ? "restore" : "max"; text: hush.t.maximize; onClicked: win.full() }
            WinBtn { visible: !win.mac && Qt.platform.os !== "linux"; shape: "close"; closes: true; text: hush.t.close; onClicked: win.close() }
        }
    }
    Item {
        id: side
        property Item hot: null
        property Item at: null
        width: win.slim ? 64 : 218; y: Theme.bar; height: parent.height - y
        HoverHandler { onHoveredChanged: if (!hovered) side.hot = null }
        Plate { to: side.at; radius: 10; color: Theme.lift }
        Plate { to: side.hot && !side.hot.on ? side.hot : null; radius: 10; color: Theme.wash }
        Behavior on width { NumberAnimation { duration: Theme.still ? 0 : 200; easing.type: Easing.OutCubic } }
        Column {
            x: 10; y: 10; width: parent.width - 20; spacing: 2
            NavRow { group: side; slim: win.slim; text: hush.t.home; icon_: "home"; on: win.page === "home"; onClicked: win.go("home") }
            NavRow { group: side; slim: win.slim; text: hush.t.all_meetings; icon_: "list"; on: win.page === "meetings" && !win.folder || win.page === "meeting" && !hush.meeting.binned && hush.folders.indexOf(hush.meeting.folder) < 0; onClicked: win.go("meetings") }
            NavRow { group: side; slim: win.slim; text: hush.t.tasks; icon_: "tasks"; on: win.page === "tasks"; count: hush.openTasks; onClicked: win.go("tasks") }
            NavRow { group: side; slim: win.slim; text: hush.t.ask_all; icon_: "ask"; on: win.page === "ask"; onClicked: win.go("ask") }
            Label { visible: hush.folders.length > 0 && !win.slim; text: hush.t.folders; color: Theme.soft; font.pixelSize: Theme.px(13); x: 11; topPadding: 20; bottomPadding: 6 }
            Item { visible: hush.folders.length > 0 && win.slim; width: 1; height: 16 }
            Repeater { model: hush.folders; NavRow { group: side; slim: win.slim; text: modelData; icon_: "folder"; on: win.page === "meetings" && win.folder === modelData || win.page === "meeting" && hush.meeting.folder === modelData; onClicked: win.go("meetings", modelData) } }
            NavRow { visible: hush.binned > 0 || win.folder === "::bin"; group: side; slim: win.slim; text: hush.t.bin; icon_: "trash"; on: win.page === "meetings" && win.folder === "::bin" || win.page === "meeting" && !!hush.meeting.binned; onClicked: win.go("meetings", "::bin") }
        }
        Column {
            x: 10; width: parent.width - 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; spacing: 6
            T.AbstractButton {
                id: tape
                readonly property bool on: win.page === "record"
                visible: !!hush.recording.on
                width: parent.width; height: win.slim ? 44 : 78
                hoverEnabled: true; focusPolicy: Qt.StrongFocus
                text: hush.t.back_to_recording
                Accessible.name: text
                onClicked: win.go("record")
                Keys.onReturnPressed: clicked()
                background: Rectangle { radius: 14; color: tape.hovered && !tape.on ? Theme.glow : Theme.lift; border { width: tape.on || tape.visualFocus ? 2 : 0; color: Theme.lamp } Behavior on color { ColorAnimation { duration: Theme.quick } } }
                contentItem: Item {
                    QuietLine { x: win.slim ? 6 : 12; y: 6; width: parent.width - 2 * x; height: 32; weight: 2; running: tape.visible && !hush.recording.paused; level: hush.level; off: win.off }
                    Label { visible: !win.slim; x: 14; y: 47; text: hush.elapsed; font.weight: Font.DemiBold }
                    Label { visible: !win.slim; anchors.right: parent.right; anchors.rightMargin: 14; y: 48; width: Math.min(implicitWidth, parent.width - 74); text: tape.on ? hush.t.recording : hush.t.back_to_recording; color: tape.on ? Theme.soft : Theme.lamp; font.pixelSize: Theme.px(13) }
                }
                scale: down ? 0.98 : 1
                Behavior on scale { NumberAnimation { duration: Theme.still ? 0 : 90 } }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
            Rectangle {
                visible: hush.update.state !== "" && !hush.recording.on
                width: parent.width; height: win.slim ? 44 : 84; radius: 14; color: Theme.lift
                Label { visible: !win.slim; x: 14; y: 14; width: parent.width - 28; text: hush.t.update_ready.replace("{0}", hush.update.version); font.weight: Font.DemiBold }
                Btn { x: win.slim ? (parent.width - width) / 2 : 6; y: win.slim ? 5 : 40; enabled: hush.update.state === "found"; icon_: win.slim ? "file" : ""; tip: win.slim ? hush.t.update_ready.replace("{0}", hush.update.version) : ""
                    text: win.slim ? "" : hush.update.state === "loading" ? hush.t.update_loading.replace("{0}", Math.round(hush.update.progress * 100)) : hush.t.update_now; tone: Theme.lamp; onClicked: hush.installUpdate() }
            }
            Btn { visible: !hush.recording.on && win.page !== "home"; width: parent.width; kind: "filled"; icon_: "mic"; implicitHeight: 40; text: win.slim ? "" : hush.t.record; tip: win.slim ? hush.t.record : ""; onClicked: hush.record("", "") }
            NavRow { group: side; slim: win.slim; text: hush.t.settings; icon_: "settings"; on: win.page === "settings"; onClicked: win.go("settings") }
        }
    }
    // The page lies on the frame ------------------------------------------------
    Rectangle {
        id: stage
        anchors { fill: parent; topMargin: Theme.bar; leftMargin: side.width; rightMargin: 8; bottomMargin: 8 }
        radius: 14; color: win.off && win.page === "record" ? Theme.room : Theme.paper
        Behavior on color { ColorAnimation { duration: Theme.still ? 0 : 320 } }
        Item {
            id: content
            width: parent.width; height: parent.height
            ParallelAnimation {
                id: arrive
                NumberAnimation { target: content; property: "opacity"; from: 0.55; to: 1; duration: 150 }
                NumberAnimation { target: content; property: "y"; from: 5; to: 0; duration: 190; easing.type: Easing.OutCubic }
            }
            HomeView { anchors.fill: parent; visible: win.page === "home"; onShowAll: win.go("meetings"); onSetup: win.go("setup"); onImportFile: picker.open() }
            MeetingsView { id: meetings; anchors.fill: parent; visible: win.page === "meetings"; folder: win.folder; onImportFile: picker.open(); onAskFolder: win.go("ask", win.folder) }
            TasksView { anchors.fill: parent; visible: win.page === "tasks" }
            Item {
                anchors.fill: parent; visible: win.page === "ask"
                Label { id: askHead; x: 48; y: 34; text: hush.t.ask_all; font.pixelSize: Theme.heading; font.weight: Font.Medium; font.letterSpacing: -0.5 }
                Pick {
                    visible: hush.folders.length > 0
                    bare: true; anchors { left: askHead.right; leftMargin: 10; verticalCenter: askHead.verticalCenter }
                    options: [{ id: "", name: hush.t.scope_all }].concat(hush.folders.map(f => ({ id: f, name: f }))); value: win.folder
                    onPicked: id => win.go("ask", id)
                }
                Chat { id: ask; anchors { top: parent.top; bottom: parent.bottom; left: parent.left; topMargin: 84; bottomMargin: 8 } width: Math.min(parent.width, 840); side: 48; hint: hush.t.ask_all_hint; emptyText: hush.t.ask_all_empty }
            }
            MeetingView { id: meetingView; anchors.fill: parent; visible: win.page === "meeting"; onVisibleChanged: if (!visible) pause(); onGone: if (win.page === "meeting") win.go("meetings") }
            RecordView { id: recordView; anchors.fill: parent; visible: win.page === "record" }
            // Built when first opened, so Hush starts faster.
            Loader { id: settings_; anchors.fill: parent; visible: win.page === "settings"; property bool seen: false; onVisibleChanged: if (visible) { asynchronous = false; seen = true } active: seen; asynchronous: true; sourceComponent: SettingsView {} }
            Loader { anchors.fill: parent; visible: win.page === "setup"; property bool seen: false; onVisibleChanged: if (visible) seen = true; active: seen; sourceComponent: SetupView { onLeave: { hush.set("setup_seen", true); win.go("home") } } }
        }
        DropArea {
            id: drop
            anchors.fill: parent
            onDropped: d => { if (d.hasUrls) for (const u of d.urls) hush.importFile(u) }
            Rectangle { anchors { fill: parent; margins: 10 } visible: drop.containsDrag; radius: 12; color: Qt.alpha(Theme.glow, 0.94); border { width: 2; color: Theme.lamp } Label { anchors.centerIn: parent; text: hush.t.import; font.pixelSize: Theme.heading; font.weight: Font.Medium; color: Theme.lamp } }
        }
    }
    Command {
        id: command
        onAsked: q => { win.go("ask"); hush.ask(q) }
        onInside: words => meetingView.find(words)
        actions: [
            hush.recording.on ? { name: hush.t.back_to_recording, icon: "mic", keys: "Ctrl R", run: () => win.go("record") } : { name: hush.t.record, icon: "mic", keys: "Ctrl R", run: () => hush.record("", "") },
            { name: hush.t.blank, icon: "plus", keys: "Ctrl N", run: () => hush.blank() },
            { name: hush.t.import, icon: "file", keys: "Ctrl O", run: () => picker.open() },
            { name: hush.t.ask_all, icon: "ask", run: () => win.go("ask") },
            { name: hush.t.tasks, icon: "tasks", run: () => win.go("tasks") },
            { name: Theme.dark ? hush.t.go_day : hush.t.go_night, icon: Theme.dark ? "sun" : "moon", run: () => hush.set("appearance", Theme.dark ? "light" : "dark") },
            { name: hush.t.settings, icon: "settings", keys: "Ctrl ,", run: () => win.go("settings") },
            { name: hush.t.all_meetings, icon: "list", keys: "Ctrl F", run: () => win.go("meetings") },
            { name: hush.t.toggle_side, icon: "side", keys: "Ctrl B", run: () => hush.set("slim", !win.slim) }
        ].concat(Theme.names.map(r => ({ name: hush.t.go_room.replace("{0}", hush.t["room_" + r]), icon: "room", run: () => hush.set("room", r) })))
         .concat(hush.folders.map(f => ({ name: f, icon: "folder", run: () => win.go("meetings", f) })))
    }
    Rectangle {
        id: toast
        property var act: null
        function show(m, label, run) { words.text = m; act = run || null; offer.text = label || ""; opacity = 1; fade.interval = run ? 8000 : 4200; fade.restart() }
        anchors { horizontalCenter: stage.horizontalCenter; bottom: stage.bottom; bottomMargin: 24 }
        width: words.width + 40 + (act ? offer.width + 6 : 0); height: words.implicitHeight + 24; radius: 14; color: Theme.ink; opacity: 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.still ? 0 : 160 } }
        Label { id: words; x: 20; anchors.verticalCenter: parent.verticalCenter; width: Math.min(520, implicitWidth); wrapMode: Text.Wrap; color: Theme.paper; Accessible.role: Accessible.AlertMessage; Accessible.name: text }
        Btn { id: offer; visible: !!toast.act; anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } implicitHeight: 30; tone: Theme.dark ? Theme.lampInk : Theme.glow; onClicked: { const run = toast.act; toast.opacity = 0; toast.act = null; run() } }
        Timer { id: fade; interval: 4200; onTriggered: toast.opacity = 0 }
    }
    FileDialog { id: picker; nameFilters: ["Audio, video, text (*.wav *.mp3 *.m4a *.mp4 *.mov *.mkv *.ogg *.opus *.flac *.webm *.aac *.wma *.txt *.md *.srt *.vtt)"]; onAccepted: hush.importFile(selectedFile) }
    Dialogue { id: close_; title: hush.t.close_title; body: hush.t.close_body; confirm: hush.t.close_yes; onConfirmed: { win.leaving = true; win.close() } }
    Native.SystemTrayIcon {
        id: tray
        visible: hush.settings.resident && hush.settings.background
        icon.source: trayIcon
        tooltip: hush.recording.on ? "Hush  " + hush.t.s_recording : "Hush"
        onActivated: reason => { if (reason !== Native.SystemTrayIcon.Context) win.forward() }
        property string about
        onMessageClicked: { win.forward(); if (about) hush.follow(about); about = "" }
        menu: Native.Menu {
            Native.MenuItem { text: hush.t.open_hush; onTriggered: win.forward() }
            Native.MenuItem { text: hush.recording.on ? hush.t.finish : hush.t.record; onTriggered: { if (hush.recording.on) hush.finish(true); else hush.record("", "") } }
            Native.MenuSeparator {}
            Native.MenuItem { text: hush.t.quit; onTriggered: win.quit() }
        }
    }
    Timer { interval: 1500; running: win.visible; onTriggered: settings_.seen = true }
    Pill { mainActive: win.active || win.leaving }
}
