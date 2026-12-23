import QtQuick
import QtQuick.Templates as T

// options: [{id, name}]; picked(id)
T.AbstractButton {
    id: p
    property var options: []
    property string value: ""
    property bool bare: false
    signal picked(string id)
    readonly property string shown: { for (let o of options) if (o.id === value) return o.name; return options.length ? options[0].name : "" }
    implicitHeight: bare ? 34 : 38
    implicitWidth: Math.min(260, label.implicitWidth + 48)
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.role: Accessible.ComboBox
    Accessible.name: shown
    onClicked: menu.opened ? menu.close() : menu.open()
    Keys.onReturnPressed: clicked()
    background: Rectangle { radius: p.bare ? height / 2 : 10; color: p.bare ? (p.hovered ? Qt.alpha(Theme.ink, 0.07) : "transparent") : Theme.lift; border.width: p.visualFocus ? 2 : p.bare ? 0 : 1; border.color: p.visualFocus ? Theme.lamp : Theme.rule }
    contentItem: Item {
        Label { id: label; text: p.shown; x: 14; width: parent.width - 44; anchors.verticalCenter: parent.verticalCenter; font.weight: p.bare ? Font.DemiBold : Font.Normal }
        Icon { name: "chevron"; size: 16; tint: Theme.soft; anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    Sheet {
        id: menu
        y: p.height + 6
        width: Math.max(p.width, 210)
        height: Math.min(list.contentHeight + 12, 320)
        onOpened: { list.currentIndex = Math.max(0, p.options.findIndex(o => o.id === p.value)); list.forceActiveFocus() }
        contentItem: ListView {
            id: list
            model: p.options
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: Bar {}
            Keys.onReturnPressed: { p.picked(p.options[currentIndex].id); menu.close() }
            delegate: MenuRow { width: list.width; text: modelData.name; ticked: modelData.id === p.value; current: ListView.isCurrentItem && list.activeFocus; onClicked: { p.picked(modelData.id); menu.close() } }
        }
    }
}
