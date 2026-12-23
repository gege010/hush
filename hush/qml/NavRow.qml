import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: n
    property string icon_: ""
    property bool on: false
    property int count: 0
    property bool slim: false
    width: parent ? parent.width : 200
    implicitHeight: 36
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    Keys.onReturnPressed: clicked()
    Tip { text: n.text; shown: n.slim && n.hovered; x: n.width + 8; y: 4 }
    background: Rectangle { radius: 10; color: n.on ? Theme.lift : n.hovered ? Qt.alpha(Theme.ink, 0.05) : "transparent"; border.width: n.visualFocus ? 2 : 0; border.color: Theme.lamp }
    contentItem: Item {
        Icon { name: n.icon_; size: 18; tint: n.on ? Theme.lamp : Theme.soft; x: n.slim ? 13 : 11; anchors.verticalCenter: parent.verticalCenter }
        Label { visible: !n.slim; text: n.text; x: 40; width: parent.width - 76; anchors.verticalCenter: parent.verticalCenter; font.weight: n.on ? Font.DemiBold : Font.Medium }
        Rectangle { visible: n.slim && n.count > 0; x: 29; y: 7; width: 7; height: 7; radius: 4; color: Theme.lamp }
        Label { visible: n.count > 0 && !n.slim; text: n.count; color: Theme.soft; font.pixelSize: Theme.px(13); anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
