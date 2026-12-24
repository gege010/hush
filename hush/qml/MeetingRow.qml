import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: row
    property var m: ({})
    property string day: m.day || ""
    implicitHeight: 64
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: m.title || ""
    onClicked: hush.open(m.id)
    Keys.onReturnPressed: clicked()
    background: Rectangle { radius: 12; color: row.hovered || row.visualFocus ? Theme.wash : Qt.alpha(Theme.ink, 0); Behavior on color { ColorAnimation { duration: Theme.quick } } border.width: row.visualFocus ? 2 : 0; border.color: Theme.lamp }
    contentItem: Item {
        Print { id: mark; x: 14; width: 84; height: 34; anchors.verticalCenter: parent.verticalCenter; weight: 1.5; marks: { row.m; return hush.print(row.m.id || "") } swell: row.hovered ? 1.3 : 1 }
        Column {
            x: 118; width: parent.width - x - side.width - 34
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4
            Label { text: row.m.title || ""; width: parent.width; font.pixelSize: Theme.px(15); font.weight: Font.DemiBold }
            Label { visible: !!row.m.summary; text: row.m.summary || ""; width: parent.width; color: Theme.soft }
        }
        Column {
            id: side
            anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
            spacing: 4
            Label { anchors.right: parent.right; text: row.m.state || (row.day + "  " + (row.m.time || "")).trim(); color: row.m.state ? Theme.lamp : Theme.soft; font.weight: row.m.state ? Font.DemiBold : Font.Normal; font.pixelSize: Theme.px(13) }
            Label { anchors.right: parent.right; visible: !!text; text: row.m.length || ""; color: Theme.soft; font.pixelSize: Theme.px(13) }
        }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
