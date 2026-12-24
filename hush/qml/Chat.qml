import QtQuick
import QtQuick.Templates as T

Item {
    id: chat
    property string hint: hush.t.ask_hint
    property string emptyText: hush.t.ask_empty
    property int side: 20
    readonly property bool busy: hush.chat.length > 0 && hush.chat[hush.chat.length - 1].live
    function focusField() { field.forceActiveFocus() }
    function send(q) { if (q.trim() && !busy) { hush.ask(q); field.text = "" } }
    ListView {
        acceptedButtons: Qt.NoButton
        id: list
        anchors { fill: parent; bottomMargin: 66; leftMargin: chat.side; rightMargin: chat.side }
        model: hush.chat
        clip: true
        spacing: 26
        topMargin: 14; bottomMargin: 14
        boundsBehavior: Flickable.StopAtBounds
        T.ScrollBar.vertical: Bar {}
        onCountChanged: Qt.callLater(positionViewAtEnd)
        onModelChanged: Qt.callLater(positionViewAtEnd)
        delegate: Column {
            id: entry
            width: ListView.view.width - 12
            spacing: 8
            readonly property var sources: modelData.sources
            function go(i) { const s = sources[i]; if (s) hush.openAt(s.meeting, s.start) }
            Label { width: parent.width; text: modelData.question; wrapMode: Text.Wrap; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; lineHeight: 1.2 }
            Label {
                width: parent.width; text: modelData.answer.replace(/MUTED/g, String(Theme.lamp)) || hush.t.s_answering
                visible: text !== ""; textFormat: Text.RichText; wrapMode: Text.Wrap; font.pixelSize: Theme.reading; lineHeight: 1.45; color: modelData.answer ? Theme.ink : Theme.soft
                onLinkActivated: l => entry.go(parseInt(l.split(":")[1]) - 1)
                HoverHandler { cursorShape: parent.hoveredLink ? Qt.PointingHandCursor : Qt.ArrowCursor }
            }
            Flow {
                width: parent.width; spacing: 6; visible: entry.sources.length > 0
                Repeater {
                    model: entry.sources
                    Rectangle {
                        width: Math.min(entry.width, chip.implicitWidth + 24); height: 30; radius: 15; color: over.hovered ? Theme.glow : Qt.alpha(Theme.ink, 0.05)
                        Label { id: chip; x: 12; width: parent.width - 24; anchors.verticalCenter: parent.verticalCenter; font.pixelSize: Theme.px(13); text: (index + 1) + "   " + modelData.title + (modelData.label ? "  " + modelData.label : "") }
                        HoverHandler { id: over; cursorShape: Qt.PointingHandCursor }
                        TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: entry.go(index) }
                    }
                }
            }
        }
    }
    Column {
        visible: !hush.chat.length
        x: chat.side; y: 14; width: Math.min(parent.width - 2 * chat.side, 520); spacing: 14
        Label { text: chat.emptyText; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.reading; lineHeight: 1.35 }
        Repeater { model: [hush.t.suggest_1, hush.t.suggest_2, hush.t.suggest_3]; Btn { text: modelData; kind: "soft"; onClicked: chat.send(modelData) } }
    }
    Field {
        id: field
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: chat.side; rightMargin: chat.side; bottomMargin: 16 }
        height: 46; rightPadding: 90
        placeholderText: chat.hint
        onAccepted: chat.send(text)
        Row {
            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
            Btn { visible: hush.chat.length > 0 && !chat.busy; icon_: "trash"; tip: hush.t.clear_chat; onClicked: hush.clearChat() }
            Btn { icon_: chat.busy ? "stop" : "send"; tip: chat.busy ? hush.t.stop : hush.t.ask; kind: "filled"; enabled: chat.busy || field.text.trim() !== ""; onClicked: chat.busy ? hush.stopWork() : chat.send(field.text) }
        }
    }
}
