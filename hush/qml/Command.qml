import QtQuick
import QtQuick.Templates as T

// The command bar: find a meeting, run an action or ask, without leaving the keyboard.
T.Popup {
    id: bar
    property var actions: []            // [{name, icon, run, keys}]
    signal asked(string question)
    property var rows: []
    property bool awake: false          // the pointer counts only once it moves
    Timer { id: wake; interval: 250; onTriggered: bar.awake = true }
    function build() {
        const q = field.text.trim().toLowerCase(), out = []
        const words = q.split(/\s+/)
        const hits = actions.filter(a => !q || words.every(w => a.name.toLowerCase().indexOf(w) >= 0))
        const found = hush.lookup(field.text).map(m => ({ name: m.title, icon: "", print: m.id, note: m.day, run: () => hush.open(m.id) }))
        if (q) { out.push(...found, ...hits, { name: hush.t.ask_this.replace("{0}", field.text.trim()), icon: "ask", run: () => bar.asked(field.text.trim()) }) }
        else out.push(...hits.slice(0, 7), ...found.slice(0, 4))
        rows = out
        list.currentIndex = 0
    }
    function choose(i) { const r = rows[i]; if (!r) return; close(); r.run() }
    parent: T.Overlay.overlay
    x: Math.round((parent.width - width) / 2); y: Math.round(parent.height * 0.13)
    width: Math.min(620, parent ? parent.width - 60 : 620); padding: 0
    height: 62 + (rows.length ? Math.min(list.contentHeight, 396) + 12 : 0)
    modal: true; focus: true
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside
    onOpened: { awake = false; wake.restart(); field.text = ""; build(); field.forceActiveFocus() }
    T.Overlay.modal: Rectangle { color: Theme.dark ? "#8c000000" : Qt.alpha(Theme.ink, 0.22) }
    background: Rectangle {
        radius: 18; color: Theme.lift; border.color: Theme.rule
        Rectangle { z: -1; anchors { fill: parent; topMargin: 10; bottomMargin: -10; leftMargin: 6; rightMargin: 6 } radius: 20; color: "#000000"; opacity: Theme.dark ? 0.4 : 0.1 }
    }
    enter: Transition { ParallelAnimation { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.quick } NumberAnimation { property: "scale"; from: 0.98; to: 1; duration: Theme.quick; easing.type: Easing.OutCubic } } }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.still ? 0 : 80 } }
    contentItem: Item {
        Icon { name: "search"; x: 22; y: 22; tint: Theme.soft }
        TextInput {
            id: field
            x: 52; width: parent.width - 74; height: 62; verticalAlignment: Text.AlignVCenter; clip: true
            color: Theme.ink; selectionColor: Theme.glow; selectedTextColor: Theme.ink; font { family: Theme.family; pixelSize: Theme.px(18) }
            Accessible.name: hush.t.command
            onTextEdited: bar.build()
            Keys.onDownPressed: list.incrementCurrentIndex()
            Keys.onUpPressed: list.decrementCurrentIndex()
            Keys.onReturnPressed: bar.choose(list.currentIndex)
            Keys.onEnterPressed: bar.choose(list.currentIndex)
            Label { visible: !field.text; text: hush.t.command; color: Theme.soft; font.pixelSize: Theme.px(18); anchors.verticalCenter: parent.verticalCenter }
        }
        Rectangle { visible: bar.rows.length > 0; y: 62; width: parent.width; height: 1; color: Theme.rule }
        ListView {
            acceptedButtons: Qt.NoButton
            id: list
            anchors { fill: parent; topMargin: 69; leftMargin: 8; rightMargin: 8; bottomMargin: 6 }
            model: bar.rows; clip: true; boundsBehavior: Flickable.StopAtBounds
            highlightMoveDuration: 0
            delegate: Rectangle {
                width: ListView.view.width; height: 44; radius: 11
                color: ListView.isCurrentItem ? Theme.glow : "transparent"
                Accessible.role: Accessible.ListItem
                Accessible.name: modelData.name
                Icon { visible: !!modelData.icon; name: modelData.icon || ""; x: 14; anchors.verticalCenter: parent.verticalCenter; tint: Theme.lamp }
                Print { visible: !!modelData.print; x: 10; width: 28; height: 22; weight: 1.2; anchors.verticalCenter: parent.verticalCenter; marks: modelData.print ? hush.print(modelData.print).filter((m, i) => i % 4 === 0) : [] }
                Label { x: 48; width: parent.width - x - tail.implicitWidth - 30; text: modelData.name; font.pixelSize: Theme.reading; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                Label { id: tail; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } text: modelData.keys || modelData.note || ""; color: Theme.soft; font.pixelSize: Theme.px(13) }
                HoverHandler { cursorShape: Qt.PointingHandCursor; onPointChanged: if (hovered && bar.awake) list.currentIndex = index }
                TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: bar.choose(index) }
            }
        }
    }
}
