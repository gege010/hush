import QtQuick

Item {
    id: row
    property var task: ({})
    signal checked(bool on)
    signal visit()
    implicitHeight: Math.max(44, words.implicitHeight + 22)
    Tick { x: 14; y: 12; on: !!row.task.done; onToggled: on => row.checked(on); Accessible.name: row.task.text || "" }
    Label { id: words; x: 46; y: 11; width: row.width - x - who.width - 40; text: row.task.text || ""; font.pixelSize: Theme.px(15); wrapMode: Text.Wrap; lineHeight: 1.25; color: row.task.done ? Theme.soft : Theme.ink; font.strikeout: !!row.task.done
        HoverHandler { cursorShape: Qt.PointingHandCursor }
        TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: row.visit() } }
    Rectangle { z: -1; anchors { fill: parent; topMargin: 1; bottomMargin: 1 } radius: 12; color: Theme.wash; opacity: under.hovered ? 1 : 0; Behavior on opacity { NumberAnimation { duration: Theme.quick } } }
    HoverHandler { id: under }
    Row {
        id: who
        anchors.right: parent.right; anchors.rightMargin: 14; y: 12; spacing: 14
        Label { visible: !!text; text: row.task.owner || ""; font.weight: Font.DemiBold }
        Label { visible: !!text; text: row.task.due || ""; color: Theme.soft }
        Btn { visible: row.task.at >= 0; icon_: "play"; tip: hush.t.jump; implicitHeight: 24; implicitWidth: 24; onClicked: row.visit() }
    }
}
