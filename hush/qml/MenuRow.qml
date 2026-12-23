import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: r
    property bool ticked: false
    property bool current: false
    property string icon_: ""
    property bool danger: false
    implicitHeight: 34
    implicitWidth: 200
    hoverEnabled: true
    Accessible.role: Accessible.MenuItem
    Accessible.name: text
    background: Rectangle { radius: 8; color: r.hovered || r.current || r.visualFocus ? Theme.glow : "transparent" }
    contentItem: Item {
        Icon { visible: r.icon_ !== ""; name: r.icon_; size: 16; tint: r.danger ? Theme.live : Theme.soft; x: 10; anchors.verticalCenter: parent.verticalCenter }
        Label { text: r.text; color: r.danger ? Theme.live : Theme.ink; x: r.icon_ ? 36 : 10; width: parent.width - x - 30; anchors.verticalCenter: parent.verticalCenter }
        Icon { visible: r.ticked; name: "check"; size: 15; tint: Theme.lamp; anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter } }
    }
}
