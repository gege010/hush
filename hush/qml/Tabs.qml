import QtQuick

// The underline is a piece of the quiet line, not a pill.
Row {
    id: tabs
    property var names: []
    property int current: 0
    signal picked(int index)
    spacing: 22
    Repeater {
        model: tabs.names
        Item {
            width: l.implicitWidth; height: 36
            activeFocusOnTab: true
            Accessible.role: Accessible.PageTab
            Accessible.name: modelData
            Keys.onReturnPressed: tabs.picked(index)
            Keys.onSpacePressed: tabs.picked(index)
            Label { id: l; text: modelData; anchors.verticalCenter: parent.verticalCenter; font.weight: Font.DemiBold; color: tabs.current === index ? Theme.ink : Theme.soft }
            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 2; radius: 1; color: Theme.lamp; visible: tabs.current === index || parent.activeFocus; opacity: tabs.current === index ? 1 : 0.4 }
            HoverHandler { cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: tabs.picked(index) }
        }
    }
}
