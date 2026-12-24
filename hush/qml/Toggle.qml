import QtQuick
import QtQuick.Templates as T

T.Switch {
    id: s
    implicitWidth: 44; implicitHeight: 26
    hoverEnabled: true
    indicator: Rectangle {
        width: 44; height: 26; radius: 13
        color: s.checked ? Theme.lamp : Qt.alpha(Theme.ink, s.hovered ? 0.32 : 0.22)
        border.width: s.visualFocus ? 2 : 0; border.color: Theme.ink
        Behavior on color { ColorAnimation { duration: Theme.quick } }
        Rectangle { x: s.checked ? 41 - width : 3; y: 3; width: s.down ? 24 : 20; height: 20; radius: 10; color: s.checked ? Theme.lampInk : "#ffffff"; Behavior on width { NumberAnimation { duration: Theme.quick } } Behavior on x { NumberAnimation { duration: Theme.quick; easing.type: Easing.OutCubic } } }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
