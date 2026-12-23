import QtQuick
import QtQuick.Templates as T

T.TextField {
    id: f
    property string icon_: ""
    implicitHeight: 38
    implicitWidth: 220
    leftPadding: icon_ ? 36 : 14; rightPadding: 14
    verticalAlignment: Text.AlignVCenter
    color: Theme.ink
    placeholderTextColor: Theme.soft
    selectionColor: Theme.glow; selectedTextColor: Theme.ink
    selectByMouse: true
    font { family: Theme.family; pixelSize: Theme.body }
    Accessible.name: placeholderText
    background: Rectangle {
        radius: 10
        color: Theme.lift
        border.width: f.activeFocus ? 2 : 1
        border.color: f.activeFocus ? Theme.lamp : Theme.rule
        Icon { visible: f.icon_ !== ""; name: f.icon_; size: 16; tint: Theme.soft; x: 12; anchors.verticalCenter: parent.verticalCenter }
        Label { visible: !f.text && !f.preeditText; text: f.placeholderText; color: Theme.soft; x: f.leftPadding; width: parent.width - f.leftPadding - 10; anchors.verticalCenter: parent.verticalCenter }
    }
}
