import QtQuick
import QtQuick.Templates as T

// A small floating panel: menus and pickers.
T.Popup {
    padding: 6
    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding          // templates do not size themselves
    implicitHeight: contentItem.implicitHeight + topPadding + bottomPadding
    margins: 10
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
    background: Rectangle {
        radius: 12; color: Theme.lift; border.color: Theme.rule
        Rectangle { z: -1; anchors.fill: parent; anchors.topMargin: 5; anchors.bottomMargin: -5; anchors.leftMargin: 2; anchors.rightMargin: 2; radius: 14; color: "#0a1a13"; opacity: Theme.dark ? 0.35 : 0.09 }
    }
    transformOrigin: T.Popup.Top
    enter: Transition { ParallelAnimation { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.quick } NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: Theme.glide; easing.type: Easing.OutCubic } } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.still ? 0 : 80 } }
}
