import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: row
    property var m: ({})
    implicitHeight: m.summary ? 68 : 52
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: m.title || ""
    onClicked: hush.open(m.id)
    Keys.onReturnPressed: clicked()
    background: Rectangle { radius: 12; color: row.hovered || row.visualFocus ? Qt.alpha(Theme.ink, 0.05) : "transparent"; border.width: row.visualFocus ? 2 : 0; border.color: Theme.lamp }
    contentItem: Item {
        Column {
            x: 14; width: parent.width - 28 - side.width - 24
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4
            Label { text: row.m.title || ""; width: parent.width; font.pixelSize: 15; font.weight: Font.DemiBold }
            Label { visible: !!row.m.summary; text: row.m.summary || ""; width: parent.width; color: Theme.soft }
        }
        Column {
            id: side
            anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
            spacing: 4
            Label { anchors.right: parent.right; text: row.m.state || (row.m.day || "") + "  " + (row.m.time || ""); color: row.m.state ? Theme.lamp : Theme.soft; font.weight: row.m.state ? Font.DemiBold : Font.Normal; font.pixelSize: 13 }
            Label { anchors.right: parent.right; visible: !!row.m.summary; text: row.m.length || ""; color: Theme.soft; font.pixelSize: 13 }
        }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
