import QtQuick
import QtQuick.Templates as T

T.ScrollBar {
    id: bar
    implicitWidth: 10
    padding: 2
    policy: T.ScrollBar.AsNeeded
    visible: size < 1
    contentItem: Rectangle { implicitWidth: 6; radius: 3; color: Theme.soft; opacity: bar.pressed ? 0.7 : bar.hovered || bar.active ? 0.45 : 0.15; Behavior on opacity { NumberAnimation { duration: Theme.quick } } }
}
