import QtQuick
import QtQuick.Templates as T

// A centred question. Put fields inside; confirmed() fires on the main button.
T.Popup {
    id: d
    property string title
    property string body
    property string confirm: hush.t.save
    property bool danger: false
    property bool canConfirm: true
    default property alias content: slot.data
    signal confirmed()
    parent: T.Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(440, parent ? parent.width - 40 : 440)
    padding: 26
    implicitHeight: contentItem.implicitHeight + topPadding + bottomPadding          // templates do not size themselves
    modal: true; focus: true
    // The second half of a double click lands beside a panel that has only just opened. It must not close it again.
    property bool settled: false
    closePolicy: settled ? T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside : T.Popup.CloseOnEscape
    onVisibleChanged: settled = false
    readonly property Timer wait: Timer { running: d.visible && !d.settled; interval: Qt.styleHints.mouseDoubleClickInterval; onTriggered: d.settled = true }
    T.Overlay.modal: Rectangle { color: Theme.dark ? "#a00a110e" : "#66304038" }
    background: Rectangle { radius: 20; color: Theme.paper; border.color: Theme.rule }
    enter: Transition { ParallelAnimation { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.still ? 0 : 140 } NumberAnimation { property: "scale"; from: 0.97; to: 1; duration: Theme.still ? 0 : 160; easing.type: Easing.OutCubic } } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.still ? 0 : 90 } }
    contentItem: Column {
        spacing: 12
        Label { text: d.title; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.title; font.weight: Font.DemiBold }
        Label { visible: text !== ""; text: d.body; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; lineHeight: 1.3 }
        Column { id: slot; width: parent.width; spacing: 10; visible: children.length > 0 }
        Row {
            anchors.right: parent.right
            topPadding: 8
            spacing: 8
            Btn { text: hush.t.cancel; onClicked: d.close() }
            Btn { text: d.confirm; kind: d.danger ? "danger" : "filled"; enabled: d.canConfirm; onClicked: { d.confirmed(); d.close() } }
        }
    }
}
