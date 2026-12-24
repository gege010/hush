import QtQuick
import QtQuick.Templates as T

// The underline is a piece of the quiet line, not a pill. A tab changes the moment it is pressed, and the tabs touch
// each other, so there is no dead space between the words.
Row {
    id: tabs
    property var names: []
    property int current: 0
    readonly property int pad: 11
    signal picked(int index)
    transform: Translate { x: -tabs.pad }
    Repeater {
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
            onPressed: tabs.picked(index)
            onClicked: if (!on) tabs.picked(index)
            Keys.onReturnPressed: tabs.picked(index)
            background: Rectangle { x: 3; y: 3; width: parent.width - 6; height: 31; radius: 9; color: tab.hovered && !tab.on ? Qt.alpha(Theme.ink, 0.05) : "transparent" }
            contentItem: Item {
                Label { id: l; x: tabs.pad; text: tab.text; anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: -2; font.weight: Font.DemiBold; color: tab.on || tab.hovered ? Theme.ink : Theme.soft }
                Rectangle { x: tabs.pad; anchors.bottom: parent.bottom; anchors.bottomMargin: 2; width: l.width; height: 2; radius: 1; color: Theme.lamp; visible: tab.on || tab.visualFocus; opacity: tab.on ? 1 : 0.4 }
            }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
        }
    }
}
