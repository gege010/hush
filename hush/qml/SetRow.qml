import QtQuick

// One setting: words on the left, control on the right.
Item {
    id: r
    property string text
    property string note: ""
    default property alias control: slot.data
    width: parent ? parent.width : 600
    implicitHeight: Math.max(56, words.height + 24, slot.height + 20)
    Column {
        id: words
        width: r.width - slot.width - 28; anchors.verticalCenter: parent.verticalCenter; spacing: 3
        Label { text: r.text; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.reading }
        Label { visible: !!r.note; text: r.note; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.px(13); lineHeight: 1.25 }
    }
    Item { id: slot; width: childrenRect.width; height: childrenRect.height; anchors { right: parent.right; verticalCenter: parent.verticalCenter } }
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.rule }
}
