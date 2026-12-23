import QtQuick
import QtQuick.Templates as T

Item {
    id: view
    property string folder: ""
    signal importFile()
    function focusSearch() { search.forceActiveFocus() }
    Label { id: head; x: 48; y: 38; text: view.folder || hush.t.all_meetings; font.pixelSize: 28; font.weight: Font.Medium; font.letterSpacing: -0.5; width: parent.width - 480 }
    Row {
        anchors { right: parent.right; rightMargin: 40; verticalCenter: head.verticalCenter }
        spacing: 6
        Field { id: search; icon_: "search"; placeholderText: hush.t.search; width: 230; onTextChanged: hush.find(text) }
        Btn { icon_: "file"; tip: hush.t.import; onClicked: view.importFile(); anchors.verticalCenter: parent.verticalCenter }
        Btn { icon_: "plus"; tip: hush.t.blank; onClicked: hush.blank(); anchors.verticalCenter: parent.verticalCenter }
    }
    ListView {
        anchors { fill: parent; topMargin: 96; leftMargin: 34; rightMargin: 34 }
        model: hush.meetings
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        bottomMargin: 30
        T.ScrollBar.vertical: Bar {}
        delegate: MeetingRow { width: ListView.view.width; m: modelData }
    }
    Label { visible: !hush.meetings.length; x: 48; y: 106; text: search.text ? hush.t.empty_search : hush.t.empty_home; color: Theme.soft }
}
