import QtQuick
import QtQuick.Templates as T

Flickable {
    acceptedButtons: Qt.NoButton
    id: flick
    property alias text: edit.text
    property string hint: ""
    property alias edit: edit
    property int size: Theme.reading
    contentWidth: width; contentHeight: edit.implicitHeight
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    T.ScrollBar.vertical: Bar {}
    TextEdit {
        id: edit
        width: flick.width - 12
        height: Math.max(implicitHeight, flick.height)
        wrapMode: TextEdit.Wrap
        color: Theme.ink
        selectionColor: Theme.glow; selectedTextColor: Theme.ink
        selectByMouse: true
        font { family: Theme.family; pixelSize: flick.size }
        Accessible.name: flick.hint
        onCursorRectangleChanged: {
            if (cursorRectangle.y < flick.contentY) flick.contentY = cursorRectangle.y
            else if (cursorRectangle.y + cursorRectangle.height > flick.contentY + flick.height) flick.contentY = cursorRectangle.y + cursorRectangle.height - flick.height
        }
        Label { visible: !edit.text && !edit.preeditText; text: flick.hint; color: Theme.soft; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: flick.size; lineHeight: 1.3 }
    }
}
