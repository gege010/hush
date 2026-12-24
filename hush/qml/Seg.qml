import QtQuick
import QtQuick.Templates as T

// A few choices side by side; the marker slides to the chosen one. options: [{id, name}]
Rectangle {
    id: seg
    property var options: []
    property string value: ""
    signal picked(string id)
    readonly property int at: Math.max(0, options.findIndex(o => o.id === value))
    implicitWidth: row.width + 6; implicitHeight: 36
    radius: 18; color: Qt.alpha(Theme.ink, 0.07)
    Rectangle {
        readonly property Item to: cells.count > seg.at ? cells.itemAt(seg.at) : null
        x: to ? to.x + 3 : 3; y: 3; width: to ? to.width : 0; height: 30; radius: 15; color: Theme.lift
        Behavior on x { NumberAnimation { duration: Theme.still ? 0 : 200; easing.type: Easing.OutCubic } }
        Behavior on width { NumberAnimation { duration: Theme.still ? 0 : 200; easing.type: Easing.OutCubic } }
    }
    Row {
        id: row
        x: 3; y: 3
        Repeater {
            id: cells
            model: seg.options
            T.AbstractButton {
                id: cell
                hoverEnabled: true; focusPolicy: Qt.StrongFocus
                onClicked: seg.picked(modelData.id)
                width: word.implicitWidth + 28; height: 30
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.name
                Accessible.checked: seg.at === index
                Keys.onReturnPressed: seg.picked(modelData.id)
                Rectangle { anchors.fill: parent; radius: 15; color: "transparent"; border { width: cell.visualFocus ? 2 : 0; color: Theme.lamp } }
                Label { id: word; anchors.centerIn: parent; text: modelData.name; font.weight: Font.DemiBold; color: seg.at === index || cell.hovered ? Theme.ink : Theme.soft; Behavior on color { ColorAnimation { duration: Theme.quick } } }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
        }
    }
}
