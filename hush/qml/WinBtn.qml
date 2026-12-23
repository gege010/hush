import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: b
    property string shape: ""
    property bool closes: false
    implicitWidth: 46; implicitHeight: Theme.bar - 4
    hoverEnabled: true
    focusPolicy: Qt.NoFocus
    Accessible.name: text
    background: Rectangle { color: b.hovered ? (b.closes ? Theme.danger : Qt.alpha(Theme.ink, 0.08)) : "transparent"; Behavior on color { ColorAnimation { duration: Theme.quick } } }
    contentItem: Item {
        Canvas {
            id: c
            property color ink: b.closes && b.hovered ? "#ffffff" : Theme.ink
            anchors.centerIn: parent; width: 11; height: 11
            onInkChanged: requestPaint()
            Connections { target: b; function onShapeChanged() { c.requestPaint() } }
            onPaint: {
                const x = getContext("2d"); x.reset(); x.strokeStyle = ink; x.lineWidth = 1; x.beginPath()
                if (b.shape === "min") { x.moveTo(0, 5.5); x.lineTo(11, 5.5) }
                else if (b.shape === "max") x.rect(0.5, 0.5, 10, 10)
                else if (b.shape === "restore") { x.rect(0.5, 2.5, 8, 8); x.moveTo(2.5, 2.5); x.lineTo(2.5, 0.5); x.lineTo(10.5, 0.5); x.lineTo(10.5, 8.5); x.lineTo(8.5, 8.5) }
                else { x.moveTo(0.5, 0.5); x.lineTo(10.5, 10.5); x.moveTo(10.5, 0.5); x.lineTo(0.5, 10.5) }
                x.stroke()
            }
        }
    }
}
