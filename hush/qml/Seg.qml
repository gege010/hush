import QtQuick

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
            Item {
                width: word.implicitWidth + 28; height: 30
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.name
                Accessible.checked: seg.at === index
                Keys.onSpacePressed: seg.picked(modelData.id)
                Keys.onReturnPressed: seg.picked(modelData.id)
                Rectangle { anchors.fill: parent; radius: 15; color: "transparent"; border { width: parent.activeFocus ? 2 : 0; color: Theme.lamp } }
                Label { id: word; anchors.centerIn: parent; text: modelData.name; font.weight: Font.DemiBold; color: seg.at === index ? Theme.ink : Theme.soft }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: seg.picked(modelData.id) }
            }
        }
    }
}
