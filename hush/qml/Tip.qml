import QtQuick
import QtQuick.Templates as T

T.ToolTip {
    id: tip
    property bool shown: false
    visible: shown
    delay: 500
    x: parent ? (parent.width - width) / 2 : 0
    y: parent ? parent.height + 6 : 0
    padding: 6; leftPadding: 10; rightPadding: 10
    margins: 8
    implicitWidth: contentItem.implicitWidth + 20
    implicitHeight: contentItem.implicitHeight + 12
    contentItem: Label { text: tip.text; font.pixelSize: Theme.small; color: Theme.paper }
    background: Rectangle { radius: 7; color: Theme.ink }
}
