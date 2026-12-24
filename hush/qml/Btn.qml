import QtQuick
import QtQuick.Templates as T

// kind: plain (quiet), filled (the one main action), soft (tinted), danger
T.Button {
    id: b
    property string kind: "plain"
    property string icon_: ""
    property string tip: ""
    property bool big: false
    property color tone: Theme.ink
    readonly property color fg: kind === "filled" ? Theme.lampInk : kind === "danger" ? "#ffffff" : kind === "soft" ? Theme.lamp : tone
    implicitHeight: big ? 46 : 34
    implicitWidth: Math.max(implicitHeight, row.implicitWidth + (text ? (big ? 40 : 26) : 16))
    opacity: enabled ? 1 : 0.45
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.name: text || tip
    Keys.onReturnPressed: clicked()
    background: Rectangle {
        radius: height / 2
        color: b.kind === "filled" ? Theme.lamp : b.kind === "danger" ? Theme.danger : b.kind === "soft" ? Theme.glow
             : b.checked ? Qt.alpha(Theme.ink, 0.1) : b.hovered ? Theme.wash : Qt.alpha(Theme.ink, 0)
        Behavior on color { ColorAnimation { duration: Theme.quick } }
        border.width: b.visualFocus ? 2 : 0
        border.color: b.kind === "filled" ? Theme.ink : Theme.lamp
        Rectangle { anchors.fill: parent; radius: parent.radius; color: b.kind === "filled" || b.kind === "danger" ? "#ffffff" : Theme.ink; opacity: b.down ? 0.14 : b.hovered && b.kind !== "plain" ? 0.08 : 0; Behavior on opacity { NumberAnimation { duration: Theme.quick } } }
    }
    contentItem: Item {
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Icon { visible: b.icon_ !== ""; name: b.icon_; tint: b.fg; size: b.big ? 20 : 17; anchors.verticalCenter: parent.verticalCenter }
            Label { visible: b.text !== ""; text: b.text; color: b.fg; font.pixelSize: Theme.px(b.big ? 16 : 14); font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    scale: down ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: Theme.still ? 0 : 90 } }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    Tip { text: b.tip; shown: b.tip !== "" && b.hovered && !b.down }
}
