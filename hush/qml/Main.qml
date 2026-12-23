import QtQuick
import QtQuick.Dialogs
import QtQuick.Window

Window {
    id: win
    property string page: "home"
    property string folder: ""
    property bool leaving: false
    width: 1180; height: 780
    minimumWidth: 940; minimumHeight: 620
    visible: true
    title: "Hush"
    color: Theme.paper
    function go(name, inFolder) {
        folder = inFolder || ""
        page = name
        if (name === "meetings") hush.showFolder(folder)
        if (name === "ask") { hush.setScope("*"); ask.focusField() }
    }
    Component.onCompleted: {
        if (!hush.setup.ready && !hush.settings.setup_seen) page = "setup"
    }
    onClosing: e => { if (hush.recording.on && !leaving) { e.accepted = false; close_.open() } else hush.shutdown() }
    Binding { target: Theme; property: "still"; value: lessMotion }
    Binding { target: Theme; property: "mode"; value: hush.settings.appearance }
    Connections {
        target: hush
        function onOpened(uid) { win.page = "meeting"; hush.setScope("") }
        function onToast(message) { toast.show(message) }
        function onRecordingChanged() { if (hush.recording.on && !win.wasRecording) win.page = "record"; win.wasRecording = hush.recording.on; if (!hush.recording.on && win.page === "record") win.page = "home" }
    }
    property bool wasRecording: false
    Shortcut { sequence: "Ctrl+R"; onActivated: hush.recording.on ? win.go("record") : hush.record("", "") }
    Shortcut { sequence: "Ctrl+N"; onActivated: hush.blank() }
    Shortcut { sequence: "Ctrl+F"; onActivated: { win.go("meetings"); meetings.focusSearch() } }
    Shortcut { sequence: "Ctrl+K"; onActivated: win.go("ask") }
    Shortcut { sequence: "Ctrl+O"; onActivated: picker.open() }
    Shortcut { sequence: "Ctrl+Shift+O"; enabled: hush.recording.on; onActivated: hush.toggleOffRecord() }
    Shortcut { sequence: "Ctrl+Shift+H"; enabled: hush.recording.on; onActivated: hush.hushBack() }

    Rectangle {
        id: side
        width: 224; height: parent.height; color: Theme.room
        Row {
            x: 20; y: 22; spacing: 10
            Image { source: appIcon; sourceSize: Qt.size(56, 56); width: 28; height: 28 }
            Label { text: "Hush"; font.pixelSize: 19; font.weight: Font.DemiBold; font.letterSpacing: -0.3; anchors.verticalCenter: parent.verticalCenter }
        }
        Column {
            x: 10; y: 74; width: parent.width - 20; spacing: 2
            NavRow { text: hush.t.home; icon_: "home"; on: win.page === "home"; onClicked: win.go("home") }
            NavRow { text: hush.t.all_meetings; icon_: "list"; on: win.page === "meetings" && !win.folder; onClicked: win.go("meetings") }
            NavRow { text: hush.t.tasks; icon_: "tasks"; on: win.page === "tasks"; count: hush.tasks.filter(t => !t.done).length; onClicked: win.go("tasks") }
            NavRow { text: hush.t.ask_all; icon_: "ask"; on: win.page === "ask"; onClicked: win.go("ask") }
            Label { visible: hush.folders.length > 0; text: hush.t.folders; color: Theme.soft; font.pixelSize: 13; x: 11; topPadding: 20; bottomPadding: 6 }
            Repeater { model: hush.folders; NavRow { text: modelData; icon_: "folder"; on: win.page === "meetings" && win.folder === modelData; onClicked: win.go("meetings", modelData) } }
        }
        Column {
            x: 10; width: parent.width - 20; anchors.bottom: parent.bottom; anchors.bottomMargin: 14; spacing: 8
            Rectangle {
                visible: hush.recording.on && win.page !== "record"
                width: parent.width; height: 74; radius: 14; color: Theme.lift
                QuietLine { x: 12; y: 8; width: parent.width - 24; height: 30; weight: 2; running: parent.visible; level: hush.level; off: !!hush.recording.off }
                Label { x: 14; y: 44; text: hush.elapsed; font.weight: Font.DemiBold }
                Label { anchors.right: parent.right; anchors.rightMargin: 14; y: 44; text: hush.t.back_to_recording; color: Theme.lamp; font.pixelSize: 13 }
                TapHandler { onTapped: win.go("record") }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
            Btn { visible: !hush.recording.on && win.page !== "home"; width: parent.width; kind: "filled"; icon_: "mic"; implicitHeight: 40; text: hush.t.record; onClicked: hush.record("", "") }
            NavRow { text: hush.t.settings; icon_: "settings"; on: win.page === "settings"; onClicked: win.go("settings") }
        }
    }
    Item {
        anchors { fill: parent; leftMargin: side.width }
        HomeView { anchors.fill: parent; visible: win.page === "home"; onShowAll: win.go("meetings"); onSetup: win.go("setup"); onImportFile: picker.open() }
        MeetingsView { id: meetings; anchors.fill: parent; visible: win.page === "meetings"; folder: win.folder; onImportFile: picker.open() }
        TasksView { anchors.fill: parent; visible: win.page === "tasks" }
        Item {
            anchors.fill: parent; visible: win.page === "ask"
            Label { x: 48; y: 38; text: hush.t.ask_all; font.pixelSize: 28; font.weight: Font.Medium; font.letterSpacing: -0.5 }
            Chat { id: ask; anchors { top: parent.top; bottom: parent.bottom; left: parent.left; topMargin: 84; bottomMargin: 12 } width: Math.min(parent.width, 820); side: 48; hint: hush.t.ask_all_hint; emptyText: hush.t.ask_all_empty }
        }
        MeetingView { anchors.fill: parent; visible: win.page === "meeting"; onVisibleChanged: if (!visible) pause(); onGone: if (win.page === "meeting") win.go("meetings") }
        RecordView { anchors.fill: parent; visible: win.page === "record" }
        SettingsView { anchors.fill: parent; visible: win.page === "settings" }
        SetupView { anchors.fill: parent; visible: win.page === "setup"; onLeave: { hush.set("setup_seen", true); win.go("home") } }
        DropArea { anchors.fill: parent; onDropped: d => { if (d.hasUrls) for (const u of d.urls) hush.importFile(u) } }
    }
    Connections { target: hush; function onModelsChanged() { if (win.page === "setup" && hush.setup.ready && !hush.setup.busy) win.go("home") } }
    Rectangle {
        id: toast
        function show(m) { words.text = m; opacity = 1; hide.restart() }
        anchors { horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: side.width / 2; bottom: parent.bottom; bottomMargin: 28 }
        width: Math.min(560, words.implicitWidth + 40); height: words.implicitHeight + 24; radius: 14; color: Theme.ink; opacity: 0; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.still ? 0 : 160 } }
        Label { id: words; anchors.centerIn: parent; width: Math.min(520, implicitWidth); wrapMode: Text.Wrap; color: Theme.paper; Accessible.role: Accessible.AlertMessage; Accessible.name: text }
        Timer { id: hide; interval: 4200; onTriggered: toast.opacity = 0 }
    }
    FileDialog { id: picker; nameFilters: ["Audio, video, text (*.wav *.mp3 *.m4a *.mp4 *.mov *.mkv *.ogg *.opus *.flac *.webm *.aac *.wma *.txt *.md *.srt *.vtt)"]; onAccepted: hush.importFile(selectedFile) }
    Dialogue { id: close_; title: hush.t.close_title; body: hush.t.close_body; confirm: hush.t.close_yes; onConfirmed: { win.leaving = true; win.close() } }
    Pill { mainActive: win.active || win.leaving }
}
