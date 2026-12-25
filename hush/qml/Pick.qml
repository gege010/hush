import QtQuick
import QtQuick.Templates as T

// options: [{id, name}]; picked(id)
T.AbstractButton {
    id: p
    property var options: []
    property string value: ""
    property bool bare: false
    signal picked(string id)
    function choose(id) { menu.close(); p.picked(id) }          // picking may make the rows anew, and a row cannot go on after that
    property string filter: ""
    readonly property bool long_: options.length > 20
    readonly property var rows: filter ? options.filter(o => (o.name + " " + o.id).toLowerCase().indexOf(filter.toLowerCase()) >= 0) : options
    readonly property string shown: { for (let o of options) if (o.id === value) return o.name; return options.length ? options[0].name : "" }
    implicitHeight: bare ? 34 : 38
    implicitWidth: Math.min(260, label.implicitWidth + 48)
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Accessible.role: Accessible.ComboBox
    Accessible.name: shown
    onClicked: menu.opened ? menu.close() : menu.open()
    Keys.onReturnPressed: clicked()
    background: Rectangle { radius: p.bare ? height / 2 : 10; color: p.bare ? (p.hovered || menu.opened ? Theme.wash : Qt.alpha(Theme.ink, 0)) : Theme.lift; border.width: p.visualFocus ? 2 : p.bare ? 0 : 1; border.color: p.visualFocus || menu.opened ? Theme.lamp : p.hovered ? Theme.soft : Theme.rule; Behavior on color { ColorAnimation { duration: Theme.quick } } Behavior on border.color { ColorAnimation { duration: Theme.quick } } }
    contentItem: Item {
        Label { id: label; text: p.shown; x: 14; width: parent.width - 44; anchors.verticalCenter: parent.verticalCenter; font.weight: p.bare ? Font.DemiBold : Font.Normal }
        Icon { name: "chevron"; size: 16; tint: Theme.soft; rotation: menu.opened ? 180 : 0; Behavior on rotation { NumberAnimation { duration: Theme.quick } } anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } }
    }
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    Sheet {
        id: menu
        y: p.height + 6
        width: Math.max(p.width, 256)
        height: Math.min(list.contentHeight + 12 + (p.long_ ? 44 : 0), 340)
        onClosed: { find.text = ""; p.filter = "" }
        onOpened: { list.currentIndex = Math.max(0, p.options.findIndex(o => o.id === p.value)); list.positionViewAtIndex(list.currentIndex, ListView.Contain); p.long_ ? find.forceActiveFocus() : list.forceActiveFocus() }
        contentItem: Item {
          Field { id: find; visible: p.long_; width: parent.width; icon_: "search"; placeholderText: hush.t.find_option; onTextChanged: { p.filter = text; list.currentIndex = 0 } Keys.onDownPressed: list.forceActiveFocus(); onAccepted: if (p.rows.length) p.choose(p.rows[0].id) }
          ListView {
              acceptedButtons: Qt.NoButton
            id: list
            anchors { fill: parent; topMargin: p.long_ ? 44 : 0 }
            model: p.rows
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            highlightFollowsCurrentItem: false
            Keys.onUpPressed: { decrementCurrentIndex(); positionViewAtIndex(currentIndex, ListView.Contain) }
            Keys.onDownPressed: { incrementCurrentIndex(); positionViewAtIndex(currentIndex, ListView.Contain) }
            T.ScrollBar.vertical: Bar {}
            Keys.onReturnPressed: if (p.rows[currentIndex]) p.choose(p.rows[currentIndex].id)
            delegate: MenuRow { width: list.width; text: modelData.name; ticked: modelData.id === p.value; sole: true; current: ListView.isCurrentItem; onHoveredChanged: if (hovered) list.currentIndex = index; onClicked: p.choose(modelData.id) }
          }
        }
    }
}
