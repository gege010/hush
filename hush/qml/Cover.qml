import QtQuick
import QtQuick.Templates as T

// A meeting as a record sleeve: its voice print, then its name. Hover to hear it stir.
T.AbstractButton {
    id: c
    property var m: ({})
    implicitHeight: Math.round(width * 0.56) + 62
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: m.title || ""
    onClicked: hush.open(m.id)
    Keys.onReturnPressed: clicked()
    background: Item {}
    contentItem: Item {
        Rectangle {
            id: sleeve
            width: parent.width; height: Math.round(parent.width * 0.56); radius: 14
            color: c.hovered || c.visualFocus ? Theme.glow : Qt.tint(Theme.paper, Qt.alpha(Theme.lamp, Theme.dark ? 0.07 : 0.055))
            border { width: c.visualFocus ? 2 : 0; color: Theme.lamp }
            Behavior on color { ColorAnimation { duration: Theme.quick } }
            Print { anchors { fill: parent; leftMargin: 18; rightMargin: 18; topMargin: 16; bottomMargin: 16 } marks: { c.m; return hush.print(c.m.id || "") } swell: c.hovered ? 1.3 : 0.9; weight: 2.2 }
            Label { visible: !!text; x: 14; y: 11; text: c.m.state || ""; color: Theme.lamp; font.weight: Font.DemiBold; font.pixelSize: Theme.px(13) }
            Label { visible: !!text; anchors { right: parent.right; bottom: parent.bottom; rightMargin: 14; bottomMargin: 10 } text: c.m.length || ""; color: Theme.soft; font.pixelSize: Theme.px(13) }
        }
        Label { id: name; y: sleeve.height + 10; x: 2; width: parent.width - 4; text: c.m.title || ""; font.pixelSize: Theme.px(15); font.weight: Font.DemiBold }
        Label { anchors.top: name.bottom; anchors.topMargin: 3; x: 2; width: parent.width - 4; text: (c.m.day || "") + "  " + (c.m.time || "") + (c.m.platform ? "  " + c.m.platform : ""); color: Theme.soft; font.pixelSize: Theme.px(13) }
    }
    scale: down ? 0.985 : 1
    Behavior on scale { NumberAnimation { duration: Theme.still ? 0 : 90 } }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
}
