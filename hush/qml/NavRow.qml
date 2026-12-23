import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: n
    property string icon_: ""
    property bool on: false
    property int count: 0
    width: parent ? parent.width : 200
    implicitHeight: 36
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    Keys.onReturnPressed: clicked()
    background: Rectangle { radius: 9; color: n.on ? Theme.lift : n.hovered ? Qt.alpha(Theme.ink, 0.05) : "transparent"; border.width: n.visualFocus ? 2 : 0; border.color: Theme.lamp }
    contentItem: Item {
        Icon { name: n.icon_; size: 18; tint: n.on ? Theme.lamp : Theme.soft; x: 11; anchors.verticalCenter: parent.verticalCenter }
        Label { text: n.text; x: 40; width: parent.width - 76; anchors.verticalCenter: parent.verticalCenter; font.weight: n.on ? Font.DemiBold : Font.Medium }
        Label { visible: n.count > 0; text: n.count; color: Theme.soft; font.pixelSize: 13; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
