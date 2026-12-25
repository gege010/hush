import QtQuick
import QtQuick.Templates as T

Item {
    id: view
    property bool all: false
    property string who: ""
    readonly property var open_: !visible ? [] : hush.tasks.filter(t => all || !t.done)
    readonly property var owners: Array.from(new Set(open_.map(t => t.owner).filter(o => o)))
    readonly property var rows: open_.filter(t => !who || t.owner === who)
    onOwnersChanged: if (visible && who && owners.indexOf(who) < 0) who = ""
    Label { id: head; x: 48; y: 34; text: hush.t.tasks; font.pixelSize: Theme.heading; font.weight: Font.Medium; font.letterSpacing: -0.5 }
    Row {
        anchors { right: parent.right; rightMargin: 48; verticalCenter: head.verticalCenter }
        spacing: 12
        Label { text: hush.t.show_done; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
        Toggle { checked: view.all; onToggled: view.all = checked; Accessible.name: hush.t.show_done }
    }
    Seg { visible: view.owners.length > 1; x: 48; y: 88; options: [{ id: "", name: hush.t.everyone }].concat(view.owners.slice(0, 6).map(o => ({ id: o, name: o }))); value: view.who; onPicked: id => view.who = id }
    Keep { list: list; rows: view.rows; on: view.visible; place: view.who + view.all }
    ListView {
        acceptedButtons: Qt.NoButton
        anchors { fill: parent; topMargin: view.owners.length > 1 ? 138 : 96; leftMargin: 34; rightMargin: 34 }
        id: list
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        bottomMargin: 30
        T.ScrollBar.vertical: Bar {}
        delegate: Column {
            width: ListView.view.width
            readonly property bool first: index === 0 || (list.model[index - 1] || {}).meeting !== modelData.meeting
            Label { visible: parent.first; x: 14; topPadding: index ? 24 : 6; bottomPadding: 4; text: modelData.title; color: Theme.soft; font.weight: Font.DemiBold; width: parent.width - 28 }
            TaskRow { width: parent.width; task: modelData; onChecked: on => hush.checkTask(modelData.meeting, modelData.index, on); onVisit: hush.openAt(modelData.meeting, modelData.at) }
        }
    }
    Column {
        visible: !list.count
        x: 48; y: 106; spacing: 6
        Label { text: hush.t.tasks_empty; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold }
        Label { text: hush.t.tasks_empty_body; color: Theme.soft }
    }
}
