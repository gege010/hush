import QtQuick

Rectangle {
    id: tick
    property bool on: false
    signal toggled(bool on)
    width: 20; height: 20; radius: 6
    color: on ? Theme.lamp : "transparent"
    border.width: on ? 0 : 1.5; border.color: activeFocus ? Theme.lamp : Theme.soft
    activeFocusOnTab: true
    Accessible.role: Accessible.CheckBox
    Accessible.checked: on
    Keys.onSpacePressed: toggled(!on)
    Icon { anchors.centerIn: parent; visible: tick.on; name: "check"; size: 15; tint: Theme.lampInk }
    MouseArea { anchors { fill: parent; margins: -7 } cursorShape: Qt.PointingHandCursor; onClicked: tick.toggled(!tick.on) }
}
