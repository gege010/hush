import QtQuick
import QtQuick.Templates as T

// The command bar: find a meeting, run an action or ask, without leaving the keyboard.
T.Popup {
    id: bar
    property var actions: []            // [{name, icon, run, keys}]
    signal asked(string question)
    signal inside(string words)          // the words are in the transcript, not in the title
    property var rows: []
    property var seen: null             // where the pointer was: it counts only once it moves
    function aim(i, p) { const moved = seen && Math.abs(p.x - seen.x) + Math.abs(p.y - seen.y) > 0.5; seen = p; if (moved) list.currentIndex = i }
    function step(by) { if (!rows.length) return; list.currentIndex = (list.currentIndex + by + rows.length) % rows.length; list.positionViewAtIndex(list.currentIndex, ListView.Contain) }
    function build() {
        const q = field.text.trim().toLowerCase(), out = []
        const words = q.split(/\s+/)
        const hits = actions.filter(a => !q || words.every(w => a.name.toLowerCase().indexOf(w) >= 0)).map(a => Object.assign({ group: hush.t.actions_group }, a))
        const found = hush.lookup(field.text).map(m => ({ name: m.title, icon: "", print: m.id, note: m.day, group: hush.t.meetings_group, run: () => { hush.open(m.id); if (q && m.inside) bar.inside(field.text.trim()) } }))
        if (q) { out.push(...found, ...hits, { name: hush.t.ask_this.replace("{0}", field.text.trim()), icon: "ask", group: hush.t.ask, run: () => bar.asked(field.text.trim()) }) }
        else out.push(...found.slice(0, 4), ...hits.slice(0, 7))
        rows = out
        list.currentIndex = 0; list.positionViewAtBeginning()
    }
    function choose(i) { const r = rows[i]; if (!r) return; close(); r.run() }
    parent: T.Overlay.overlay
    x: Math.round((parent.width - width) / 2); y: Math.round(parent.height * 0.13)
    width: Math.min(620, parent ? parent.width - 60 : 620); padding: 0
    height: 62 + (rows.length ? Math.min(list.contentHeight, 420, parent ? parent.height * 0.8 - 120 : 420) + 12 + 34 : 0)
    modal: true; focus: true
    // The second half of a double click lands beside a panel that has only just opened. It must not close it again.
    property bool settled: false
    closePolicy: settled ? T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutside : T.Popup.CloseOnEscape
    onVisibleChanged: settled = false
    readonly property Timer wait: Timer { running: bar.visible && !bar.settled; interval: Qt.styleHints.mouseDoubleClickInterval; onTriggered: bar.settled = true }
    // Ready before it is drawn: letters typed while it fades in must count.
    onAboutToShow: { seen = null; field.text = ""; build(); field.forceActiveFocus() }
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
            focus: true
            x: 52; width: parent.width - 74; height: 62; verticalAlignment: Text.AlignVCenter; clip: true
            color: Theme.ink; selectionColor: Theme.glow; selectedTextColor: Theme.ink; font { family: Theme.family; pixelSize: Theme.px(18) }
            Accessible.name: hush.t.command
            onTextEdited: bar.build()
            Keys.onDownPressed: bar.step(1)
            Keys.onUpPressed: bar.step(-1)
            Keys.onReturnPressed: bar.choose(list.currentIndex)
            Keys.onEnterPressed: bar.choose(list.currentIndex)
            Label { visible: !field.text; text: hush.t.command; color: Theme.soft; font.pixelSize: Theme.px(18); anchors.verticalCenter: parent.verticalCenter }
        }
        Rectangle { visible: bar.rows.length > 0; y: 62; width: parent.width; height: 1; color: Theme.rule }
        ListView {
            id: list
            acceptedButtons: Qt.NoButton
            anchors { fill: parent; topMargin: 66; leftMargin: 8; rightMargin: 8; bottomMargin: 40 }
            model: bar.rows; clip: true; boundsBehavior: Flickable.StopAtBounds
            highlightFollowsCurrentItem: false          // following the pointer must not scroll the list under it
            T.ScrollBar.vertical: Bar {}
            Rectangle {
                parent: list.contentItem; z: -1
                visible: !!list.currentItem
                y: list.currentItem ? list.currentItem.y + list.currentItem.head : 0
                width: list.width; height: 44; radius: 11; color: Theme.glow
                Behavior on y { enabled: bar.opened; NumberAnimation { duration: Theme.still ? 0 : 90; easing.type: Easing.OutCubic } }
            }
            delegate: Item {
                id: row
                readonly property bool opens: index === 0 || bar.rows[index - 1].group !== modelData.group
                readonly property int head: opens ? 30 : 0
                readonly property bool on: ListView.isCurrentItem
                width: ListView.view.width; height: 44 + head
                Label { visible: row.opens; x: 14; y: 9; text: modelData.group || ""; color: Theme.soft; font { pixelSize: Theme.px(12); weight: Font.DemiBold } }
                T.AbstractButton {
                    y: row.head; width: parent.width; height: 44
                    hoverEnabled: true; focusPolicy: Qt.NoFocus
                    text: modelData.name
                    Accessible.role: Accessible.ListItem
                    Accessible.name: text
                    onPressed: list.currentIndex = index
                    onClicked: bar.choose(index)
                    contentItem: Item {
                        Icon { visible: !!modelData.icon; name: modelData.icon || ""; x: 14; anchors.verticalCenter: parent.verticalCenter; tint: row.on ? Theme.lamp : Theme.soft }
                        Print { visible: !!modelData.print; x: 10; width: 28; height: 22; weight: 1.2; anchors.verticalCenter: parent.verticalCenter; marks: modelData.print ? hush.print(modelData.print).filter((m, i) => i % 4 === 0) : [] }
                        Label { x: 48; width: parent.width - x - tail.implicitWidth - 30; text: modelData.name; font.pixelSize: Theme.reading; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                        Label { id: tail; anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } text: modelData.keys || modelData.note || ""; color: Theme.soft; font.pixelSize: Theme.px(13) }
                    }
                    HoverHandler { cursorShape: Qt.PointingHandCursor; onPointChanged: bar.aim(index, point.scenePosition) }
                }
            }
        }
        Label { visible: bar.rows.length > 0; anchors { left: parent.left; leftMargin: 22; bottom: parent.bottom; bottomMargin: 11 } text: hush.t.command_keys; color: Theme.soft; font.pixelSize: Theme.px(12) }
    }
}
