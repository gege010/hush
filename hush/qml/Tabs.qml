import QtQuick
import QtQuick.Templates as T

// The underline is a piece of the quiet line, not a pill, and slides to the chosen word. A tab changes the moment it is
// pressed, and the tabs touch each other, so there is no dead space between the words.
Item {
    id: tabs
    property var names: []
    property int current: 0
    readonly property int pad: 11
    property Item hot: null
    signal picked(int index)
    implicitWidth: row.width; implicitHeight: 40
    transform: Translate { x: -tabs.pad }
    HoverHandler { onHoveredChanged: if (!hovered) tabs.hot = null }
    Plate { to: tabs.hot && !tabs.hot.on ? tabs.hot : null; inset: 3; radius: 9; color: Theme.wash }
    Row {
        id: row
        Repeater {
            id: cells
            model: tabs.names
            T.AbstractButton {
                id: tab
                readonly property bool on: tabs.current === index
                implicitWidth: l.implicitWidth + 2 * tabs.pad; implicitHeight: 40
                hoverEnabled: true
                focusPolicy: Qt.StrongFocus
                text: modelData
                Accessible.role: Accessible.PageTab
                Accessible.name: modelData
                onHoveredChanged: if (hovered) tabs.hot = tab; else if (tabs.hot === tab) tabs.hot = null
                onPressed: tabs.picked(index)
                onClicked: if (!on) tabs.picked(index)
                Keys.onReturnPressed: tabs.picked(index)
                Keys.onLeftPressed: if (index > 0) { tabs.picked(index - 1); cells.itemAt(index - 1).forceActiveFocus(Qt.TabFocusReason) }
                Keys.onRightPressed: if (index < cells.count - 1) { tabs.picked(index + 1); cells.itemAt(index + 1).forceActiveFocus(Qt.TabFocusReason) }
                background: Rectangle { x: 3; y: 3; width: parent.width - 6; height: parent.height - 6; radius: 9; color: "transparent"; border { width: tab.visualFocus ? 2 : 0; color: Theme.lamp } }
                contentItem: Item { Label { id: l; x: tabs.pad; text: tab.text; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: -1; font.weight: Font.DemiBold; color: tab.on || tabs.hot === tab ? Theme.ink : Theme.soft; Behavior on color { ColorAnimation { duration: Theme.quick } } } }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
        }
    }
    Rectangle {
        readonly property Item to: cells.count > tabs.current ? cells.itemAt(tabs.current) : null
        x: to ? to.x + tabs.pad : 0; y: 36; width: to ? to.width - 2 * tabs.pad : 0; height: 2; radius: 1; color: Theme.lamp
        Behavior on x { NumberAnimation { duration: Theme.glide; easing.type: Easing.OutCubic } }
        Behavior on width { NumberAnimation { duration: Theme.glide; easing.type: Easing.OutCubic } }
    }
}
