import QtQuick
import QtQuick.Templates as T

Item {
    id: view
    property bool all: false
    readonly property var rows: hush.tasks.filter(t => all || !t.done)
    Label { id: head; x: 48; y: 38; text: hush.t.tasks; font.pixelSize: 28; font.weight: Font.Medium; font.letterSpacing: -0.5 }
    Row {
        anchors { right: parent.right; rightMargin: 48; verticalCenter: head.verticalCenter }
        spacing: 12
        Label { text: hush.t.show_done; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
        Toggle { checked: view.all; onToggled: view.all = checked; Accessible.name: hush.t.show_done }
    }
    ListView {
        anchors { fill: parent; topMargin: 96; leftMargin: 34; rightMargin: 34 }
        model: view.rows
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        bottomMargin: 30
        T.ScrollBar.vertical: Bar {}
        delegate: Column {
            width: ListView.view.width
            readonly property bool first: index === 0 || view.rows[index - 1].meeting !== modelData.meeting
            Label { visible: parent.first; x: 14; topPadding: index ? 24 : 6; bottomPadding: 4; text: modelData.title; color: Theme.soft; font.weight: Font.DemiBold; width: parent.width - 28 }
            TaskRow { width: parent.width; task: modelData; onChecked: on => hush.checkTask(modelData.meeting, modelData.index, on); onVisit: hush.openAt(modelData.meeting, modelData.at) }
        }
    }
    Column {
        visible: !view.rows.length
        x: 48; y: 106; spacing: 6
        Label { text: hush.t.tasks_empty; font.pixelSize: 17; font.weight: Font.DemiBold }
        Label { text: hush.t.tasks_empty_body; color: Theme.soft }
    }
}
