import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: r
    property bool ticked: false
    property bool current: false
    property bool sole: false            // the list decides which row is lit, so there is only ever one
    property string icon_: ""
    property bool danger: false
    implicitHeight: 34
    implicitWidth: 200
    hoverEnabled: true
    Accessible.role: Accessible.MenuItem
    Accessible.name: text
    background: Rectangle { radius: 8; color: r.current || !r.sole && (r.hovered || r.visualFocus) ? Theme.glow : "transparent" }
    opacity: enabled ? 1 : 0.45
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    contentItem: Item {
        Icon { visible: r.icon_ !== ""; name: r.icon_; size: 16; tint: r.danger ? Theme.live : Theme.soft; x: 10; anchors.verticalCenter: parent.verticalCenter }
        Label { text: r.text; color: r.danger ? Theme.live : Theme.ink; x: r.icon_ ? 36 : 10; width: parent.width - x - 30; anchors.verticalCenter: parent.verticalCenter }
        Icon { visible: r.ticked; name: "check"; size: 15; tint: Theme.lamp; anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter } }
    }
}
