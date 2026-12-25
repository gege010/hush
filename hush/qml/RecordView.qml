import QtQuick
import QtQuick.Templates as T

Item {
    id: rec
    readonly property var r: hush.recording
    property string shownFor: ""
    onRChanged: {
        if (r.on && shownFor !== r.uid) { shownFor = r.uid; title.text = r.title; jot.text = r.jottings }
        // It may also end from the tray, a shortcut or by itself, a moment after the last letter.
        else if (!r.on && shownFor) { const id = shownFor; shownFor = ""; if (saver.running) hush.setJottings(id, jot.text); if (title.activeFocus) hush.setTitle(id, title.text) }
    }
    Component.onCompleted: rChanged()
    function mark() {
        const stamp = "[" + hush.elapsed + "] "
        jot.text = jot.text + (jot.text && !jot.text.endsWith("\n") ? "\n" : "") + stamp
        jot.edit.cursorPosition = jot.text.length
        jot.edit.forceActiveFocus()
        line.pluck(line.width * 0.12, 0.25)
    }
    TextInput {
        id: title
        x: 48; y: 34; width: parent.width - 260; clip: true
        color: Theme.ink; selectionColor: Theme.glow; selectedTextColor: Theme.ink; selectByMouse: true
        font { family: Theme.family; pixelSize: Theme.heading; weight: Font.Medium; letterSpacing: -0.5 }
        Accessible.name: hush.t.new_meeting
        onEditingFinished: { hush.setTitle(rec.r.uid, text); if (!text.trim()) text = rec.r.title || "" }
    }
    Row {
        anchors { right: parent.right; rightMargin: 48; verticalCenter: title.verticalCenter }
        spacing: 10
        Rectangle { width: 9; height: 9; radius: 5; anchors.verticalCenter: parent.verticalCenter; color: rec.r.paused || rec.r.off ? Theme.soft : Theme.live }
        Label { text: hush.elapsed; font.pixelSize: Theme.px(30); font.weight: Font.Medium; font.letterSpacing: -0.5; anchors.verticalCenter: parent.verticalCenter }
    }
    Item {
        id: columns
        anchors { fill: parent; topMargin: 252; bottomMargin: 92; leftMargin: 48; rightMargin: 48 }
        Column {
            width: parent.width * 0.44; height: parent.height; spacing: 12
            Label { text: hush.t.my_notes; font.weight: Font.DemiBold; color: Theme.soft }
            Area { id: jot; width: parent.width; height: parent.height - 32; size: 17; hint: hush.t.jot; edit.onTextChanged: saver.restart() }
            Timer { id: saver; interval: 400; onTriggered: if (rec.r.on) hush.setJottings(rec.r.uid, jot.text) }
        }
        Column {
            x: parent.width * 0.5; width: parent.width * 0.5; height: parent.height; spacing: 12
            Label { text: hush.t.live_transcript; font.weight: Font.DemiBold; color: Theme.soft }
            Label { visible: !hush.lines.length; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.reading; lineHeight: 1.35; text: rec.r.live ? hush.t.live_wait : hush.t.live_off }
            ListView {
                acceptedButtons: Qt.NoButton
                id: lines
                width: parent.width; height: parent.height - 32
                clip: true; spacing: 12
                boundsBehavior: Flickable.StopAtBounds
                // New lines follow at the end, unless the user scrolled up to read something again.
                property bool stick: true
                property bool filling: false
                readonly property var rows: hush.lines
                onContentYChanged: if (!filling) stick = atYEnd
                onRowsChanged: {
                    const y = contentY
                    filling = true
                    model = rows
                    forceLayout()
                    if (stick) { positionViewAtEnd(); Qt.callLater(() => { positionViewAtEnd(); filling = false }) } else { contentY = y; filling = false }
                }
                T.ScrollBar.vertical: Bar {}
                delegate: Column {
                    width: ListView.view.width - 14; spacing: 2
                    Row { spacing: 8; Label { text: modelData.speaker; color: Theme.voice(modelData.voice); font.weight: Font.DemiBold; font.pixelSize: Theme.px(13) } Label { text: modelData.clock; color: Theme.soft; font.pixelSize: Theme.px(13) } }
                    Label { width: parent.width; text: modelData.text; wrapMode: Text.Wrap; font.pixelSize: Theme.reading; lineHeight: 1.35 }
                }
            }
        }
    }
    QuietLine { id: line; anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 78 } height: 156; weight: 3; touch: true; running: rec.r.on && !rec.r.paused; level: hush.level; off: rec.r.off }
    Label { visible: rec.r.off || rec.r.paused; anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 112 } text: rec.r.off ? hush.t.off_record_on : hush.t.paused; color: Theme.soft; font.weight: Font.DemiBold }
    // Everything you may need mid-sentence, in one place.
    Rectangle {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 18 }
        width: dock.width + 16; height: 58; radius: 29; color: Theme.lift; border.color: Theme.rule
        Row {
            id: dock
            anchors.centerIn: parent; spacing: 4
            Btn { text: rec.r.off ? hush.t.back_on : hush.t.off_record; icon_: "quiet"; kind: rec.r.off ? "filled" : "soft"; implicitHeight: 42; onClicked: hush.toggleOffRecord() }
            Btn { text: hush.t.hush_30; icon_: "hush"; implicitHeight: 42; onClicked: { hush.hushBack(); line.pluck(line.width * 0.5, -0.3) } }
            Btn { text: rec.width < 780 ? "" : hush.t.mark; tip: text ? "" : hush.t.mark; icon_: "mark"; implicitHeight: 42; onClicked: rec.mark() }
            Btn { readonly property string says: rec.r.paused ? hush.t.resume : hush.t.pause; text: rec.width < 780 ? "" : says; tip: text ? "" : says; icon_: rec.r.paused ? "play" : "pause"; implicitHeight: 42; onClicked: hush.togglePause() }
            Btn { kind: "filled"; text: hush.t.finish; icon_: "stop"; implicitHeight: 42; onClicked: { hush.finish(true) } }
        }
    }
}
