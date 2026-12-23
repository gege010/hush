import QtQuick

// First run: what will be downloaded, why, and how far along it is.
Item {
    id: v
    signal leave()
    readonly property var s: hush.setup
    Column {
        anchors.centerIn: parent
        width: Math.min(540, parent.width - 80)
        spacing: 16
        Label { text: hush.t.setup_title; font.pixelSize: Theme.display; font.weight: Font.Medium; font.letterSpacing: -0.7 }
        Label { text: hush.t.setup_body; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.reading; color: Theme.soft; lineHeight: 1.4 }
        Item { width: 1; height: 4 }
        Repeater {
            model: v.s.parts
            Item {
                width: parent.width; height: 34
                Label { text: modelData.job; font.pixelSize: Theme.reading; anchors.verticalCenter: parent.verticalCenter }
                Label { anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: modelData.name; color: Theme.soft }
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.rule }
            }
        }
        Label { text: hush.t.setup_picked.replace("{0}", v.s.memory); color: Theme.soft; font.pixelSize: Theme.px(13) }
        Item {
            width: parent.width; height: 46
            Row {
                visible: !v.s.busy; spacing: 8
                Btn { big: true; kind: "filled"; text: hush.t.setup_get + "  " + v.s.size; onClicked: hush.getRecommended() }
                Btn { big: true; text: hush.t.setup_later; onClicked: v.leave() }
            }
            Column {
                visible: v.s.busy; width: parent.width; spacing: 10
                Rectangle { width: parent.width; height: 3; radius: 2; color: Theme.rule; Rectangle { height: 3; radius: 2; color: Theme.lamp; width: parent.width * v.s.progress; Behavior on width { NumberAnimation { duration: Theme.still ? 0 : 250 } } } }
                Row { spacing: 8; Label { text: Math.round(v.s.progress * 100) + "%  /  " + v.s.size; anchors.verticalCenter: parent.verticalCenter } Btn { text: hush.t.setup_later; onClicked: v.leave() } }
            }
        }
    }
}
