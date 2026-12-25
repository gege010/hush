import QtQuick
import QtQuick.Templates as T

Item {
    id: view
    property string folder: ""
    readonly property bool shelf: hush.settings.shelf
    readonly property var rows: hush.meetings
    readonly property bool bin: folder === "::bin"
    signal importFile()
    signal askFolder()
    function focusSearch() { search.forceActiveFocus() }
    Label { id: head; x: 48; y: 34; text: view.bin ? hush.t.bin : view.folder || hush.t.all_meetings; font.pixelSize: Theme.heading; font.weight: Font.Medium; font.letterSpacing: -0.5; width: tools.x - x - 16 }
    Row {
        id: tools
        anchors { right: parent.right; rightMargin: 40; verticalCenter: head.verticalCenter }
        spacing: 6
        Field { id: search; icon_: "search"; placeholderText: hush.t.search; width: Math.max(130, Math.min(220, view.width - 570)); onTextChanged: hush.find(text) }
        Seg { options: [{ id: "1", name: hush.t.covers }, { id: "", name: hush.t.rows }]; value: view.shelf ? "1" : ""; onPicked: id => hush.set("shelf", id === "1"); anchors.verticalCenter: parent.verticalCenter }
        Btn { visible: view.folder !== "" && !view.bin; icon_: "ask"; tip: hush.t.ask; onClicked: view.askFolder(); anchors.verticalCenter: parent.verticalCenter }
        Btn { visible: view.bin && view.rows.length > 0; text: hush.t.empty_bin; tone: Theme.live; onClicked: empty.open(); anchors.verticalCenter: parent.verticalCenter }
        Btn { visible: !view.bin; icon_: "file"; tip: hush.t.import; onClicked: view.importFile(); anchors.verticalCenter: parent.verticalCenter }
        Btn { visible: !view.bin; icon_: "plus"; tip: hush.t.blank; onClicked: hush.blank(); anchors.verticalCenter: parent.verticalCenter }
    }
    Label { id: binNote; visible: view.bin && view.rows.length > 0; x: 48; y: 78; text: hush.t.bin_note; color: Theme.soft }
    Keep { list: grid; rows: view.rows; on: grid.visible; place: view.folder + " " + search.text }
    Keep { list: plain; rows: view.rows; on: plain.visible; place: view.folder + " " + search.text }
    GridView {
        acceptedButtons: Qt.NoButton
        id: grid
        visible: view.shelf
        anchors { fill: parent; topMargin: binNote.visible ? 112 : 96; leftMargin: 38; rightMargin: 30 }
        clip: true; boundsBehavior: Flickable.StopAtBounds; bottomMargin: 20
        readonly property int across: Math.max(2, Math.floor(width / 270))
        cellWidth: Math.floor(width / across); cellHeight: Math.round((cellWidth - 20) * 0.56) + 88
        T.ScrollBar.vertical: Bar {}
        delegate: Item { width: grid.cellWidth; height: grid.cellHeight; Cover { x: 10; y: 4; width: parent.width - 20; m: modelData } }
    }
    ListView {
        acceptedButtons: Qt.NoButton
        visible: !view.shelf
        anchors { fill: parent; topMargin: binNote.visible ? 106 : 90; leftMargin: 34; rightMargin: 34 }
        id: plain
        clip: true; boundsBehavior: Flickable.StopAtBounds; bottomMargin: 30
        T.ScrollBar.vertical: Bar {}
        delegate: Column {
            width: ListView.view.width
            Label { visible: index === 0 || (plain.model[index - 1] || {}).day !== modelData.day; x: 14; topPadding: index ? 22 : 8; bottomPadding: 6; text: modelData.day; color: Theme.soft; font.weight: Font.DemiBold }
            MeetingRow { width: parent.width; m: modelData; day: "" }
        }
    }
    Label { visible: !view.rows.length; x: 48; y: 106; text: search.text ? hush.t.empty_search : view.bin ? hush.t.bin_empty : hush.t.empty_home; color: Theme.soft }
    Dialogue { id: empty; title: hush.t.empty_bin_title; body: hush.t.empty_bin_body; confirm: hush.t.empty_bin; danger: true; onConfirmed: hush.emptyBin() }
}
