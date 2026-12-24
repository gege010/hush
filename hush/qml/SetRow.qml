import QtQuick

// One setting: words on the left, control on the right.
Item {
    id: r
    property string text
    property string note: ""
    default property alias control: slot.data
    width: parent ? parent.width : 600
    implicitHeight: Math.max(56, words.height + 24, slot.height + 20)
    // A row with a switch works as a whole: press the words and the switch turns.
    readonly property var flip: { const c = slot.children; return c.length === 1 && c[0] instanceof Toggle ? c[0] : null }
    MouseArea { id: whole; enabled: !!r.flip && r.flip.enabled; hoverEnabled: enabled; anchors { fill: parent; leftMargin: -12; rightMargin: -12 } cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: { r.flip.toggle(); r.flip.toggled() } }
    Rectangle { anchors { fill: whole; topMargin: 3; bottomMargin: 4 } radius: 10; color: Theme.wash; opacity: whole.enabled && whole.containsMouse ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.quick } } }
    Column {
        id: words
        width: r.width - slot.width - 28; anchors.verticalCenter: parent.verticalCenter; spacing: 3
        Label { text: r.text; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.reading }
        Label { visible: !!r.note; text: r.note; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.px(13); lineHeight: 1.25 }
    }
    Item { id: slot; width: childrenRect.width; height: childrenRect.height; anchors { right: parent.right; verticalCenter: parent.verticalCenter } }
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.rule }
}
