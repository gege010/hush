import QtQuick
import QtQuick.Window

// A small window that floats above the call: recording controls, call prompts and dictation.
Window {
    id: pill
    property bool mainActive: true
    readonly property string mode: hush.dictation ? "dictate" : hush.prompt.kind ? "prompt" : hush.recording.on && !mainActive ? "record" : ""
    visible: mode !== ""
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    width: row.implicitWidth + 44; height: 68
    x: Screen.virtualX + (Screen.width - width) / 2
    y: Screen.virtualY + 18
    title: "Hush"
    Rectangle {
        anchors { fill: parent; margins: 6 }
        radius: height / 2; color: Theme.paper; border.color: Theme.rule
        DragHandler { target: null; onActiveChanged: if (active) pill.startSystemMove() }
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 10
            QuietLine { visible: pill.mode !== "prompt"; width: 110; height: 36; weight: 2; running: visible; level: pill.mode === "dictate" ? (hush.dictation === "dictating" ? 0.5 : 0) : hush.level; off: !!hush.recording.off; anchors.verticalCenter: parent.verticalCenter }
            Label { visible: pill.mode === "record"; text: hush.elapsed; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
            Label { visible: pill.mode === "dictate"; text: hush.dictation ? hush.t[hush.dictation] : ""; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter; rightPadding: 8 }
            Btn { visible: pill.mode === "record"; icon_: "quiet"; kind: hush.recording.off ? "filled" : "plain"; tip: hush.t.off_record; onClicked: hush.toggleOffRecord(); anchors.verticalCenter: parent.verticalCenter }
            Btn { visible: pill.mode === "record"; text: hush.t.finish; kind: "filled"; onClicked: hush.finish(true); anchors.verticalCenter: parent.verticalCenter }
            Label { visible: pill.mode === "prompt"; text: hush.prompt.text; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter; leftPadding: 10 }
            Btn { visible: pill.mode === "prompt"; text: hush.prompt.kind === "ended" ? hush.t.keep_going : hush.t.dismiss; onClicked: hush.dismissPrompt(); anchors.verticalCenter: parent.verticalCenter }
            Btn { visible: pill.mode === "prompt"; text: hush.prompt.kind === "ended" ? hush.t.finish : hush.t.call_record; kind: "filled"; onClicked: hush.prompt.kind === "ended" ? hush.finish(true) : hush.record("", hush.prompt.platform); anchors.verticalCenter: parent.verticalCenter }
        }
    }
}
