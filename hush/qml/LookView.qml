import QtQuick

// Appearance. Everything changes the real window at once, so the app is its own preview.
Column {
    id: look
    readonly property var s: hush.settings
    spacing: 0
    Row {
        width: parent.width; topPadding: 4; bottomPadding: 14
        Label { width: parent.width - when.width; text: hush.t.room_hint; color: Theme.soft; font.pixelSize: Theme.reading; anchors.verticalCenter: when.verticalCenter }
        Seg { id: when; options: [{ id: "light", name: hush.t.light }, { id: "dark", name: hush.t.dark }, { id: "system", name: hush.t.system }]; value: look.s.appearance; onPicked: id => hush.set("appearance", id) }
    }
    Grid {
        id: rooms
        width: parent.width; columns: 3; spacing: 14; bottomPadding: 20
        Repeater {
            model: Theme.names
            Item {
                id: card
                readonly property var c: Theme.look(modelData, Theme.dark)
                readonly property bool on: look.s.room === modelData
                width: (rooms.width - 28) / 3; height: 148
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: hush.t["room_" + modelData]
                Accessible.checked: on
                Keys.onSpacePressed: hush.set("room", modelData)
                Keys.onReturnPressed: hush.set("room", modelData)
                // The room in miniature: frame, page, string and lamp.
                Rectangle {
                    width: parent.width; height: 114; radius: 14; color: card.c.room
                    border { width: card.on || card.activeFocus ? 2 : 1; color: card.on ? Theme.lamp : card.activeFocus ? Theme.ink : Theme.rule }
                    Column { x: 12; y: 16; spacing: 7; Repeater { model: [22, 16, 19]; Rectangle { width: modelData; height: 3; radius: 2; color: card.c.soft; opacity: 0.6 } } }
                    Rectangle {
                        x: 44; y: 12; width: parent.width - 52; height: 94; radius: 9; color: card.c.paper
                        Rectangle { x: 12; y: 13; width: 46; height: 5; radius: 3; color: card.c.ink }
                        QuietLine { id: mini; y: 24; width: parent.width; height: 44; weight: 1.6; touch: true; ink: card.c.lamp }
                        Rectangle { x: 12; y: 74; width: 40; height: 11; radius: 6; color: card.c.lamp }
                    }
                    HoverHandler { cursorShape: Qt.PointingHandCursor; onHoveredChanged: if (hovered) mini.pluck(mini.width * 0.35, 0.22) }
                }
                Label { y: 121; x: 2; text: hush.t["room_" + modelData]; font.weight: card.on ? Font.DemiBold : Font.Medium; color: card.on ? Theme.lamp : Theme.ink }
                TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: hush.set("room", modelData) }
            }
        }
    }
    Rectangle { width: parent.width; height: 1; color: Theme.rule }
    SetRow {
        text: hush.t.lamp; note: hush.t.lamp_hint
        Row {
            spacing: 10
            Btn { visible: look.s.hue !== ""; text: hush.t.lamp_reset; onClicked: hush.set("hue", ""); anchors.verticalCenter: parent.verticalCenter }
            Item {
                id: slider
                width: 250; height: 34
                property int hue: look.s.hue === "" ? Math.max(0, Math.round(Theme.lamp.hslHue * 360)) : parseInt(look.s.hue)
                function choose(x) { hush.set("hue", String(Math.max(0, Math.min(359, Math.round((x - 12) / (width - 24) * 359))))) }
                activeFocusOnTab: true
                Accessible.role: Accessible.Slider
                Accessible.name: hush.t.lamp
                Keys.onLeftPressed: hush.set("hue", String((hue + 355) % 360))
                Keys.onRightPressed: hush.set("hue", String((hue + 5) % 360))
                Repeater { model: 46; Rectangle { x: 12 + index * 226 / 46; y: 13; width: index === 45 ? 226 / 46 : 226 / 46 + 1; height: 8; topLeftRadius: index ? 0 : 4; bottomLeftRadius: index ? 0 : 4; topRightRadius: index === 45 ? 4 : 0; bottomRightRadius: index === 45 ? 4 : 0; color: Theme.tint(index * 359 / 45, Theme.dark) } }
                Rectangle { x: slider.hue / 359 * (slider.width - 24); y: 5; width: 24; height: 24; radius: 12; color: Theme.lamp; border { width: 3; color: Theme.lift } scale: grab.pressed ? 1.15 : 1; Behavior on scale { NumberAnimation { duration: Theme.quick } }
                    Rectangle { anchors { fill: parent; margins: -2 } radius: 14; color: "transparent"; border { width: slider.activeFocus ? 2 : 1; color: slider.activeFocus ? Theme.ink : Theme.rule } } }
                MouseArea { id: grab; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onPressed: m => slider.choose(m.x); onPositionChanged: m => slider.choose(m.x) }
            }
        }
    }
    SetRow {
        text: hush.t.line_style; note: hush.t.line_hint
        Row {
            spacing: 8
            Repeater {
                model: ["silk", "thread", "bars", "dots"]
                Rectangle {
                    id: kind
                    readonly property bool on: look.s.line === modelData
                    width: 104; height: 74; radius: 12; color: on ? Theme.glow : "transparent"
                    border { width: on || activeFocus ? 2 : 1; color: on || activeFocus ? Theme.lamp : Theme.rule }
                    activeFocusOnTab: true
                    Accessible.role: Accessible.RadioButton
                    Accessible.name: hush.t["line_" + modelData]
                    Keys.onSpacePressed: hush.set("line", modelData)
                    QuietLine { id: sample; x: 8; y: 6; width: 88; height: 40; weight: 2; style: modelData; touch: true }
                    Label { anchors.horizontalCenter: parent.horizontalCenter; y: 49; text: hush.t["line_" + modelData]; font.pixelSize: Theme.px(13); font.weight: Font.DemiBold; color: kind.on ? Theme.lamp : Theme.soft }
                    HoverHandler { cursorShape: Qt.PointingHandCursor; onHoveredChanged: if (hovered) sample.pluck(20, 0.3) }
                    TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: { hush.set("line", modelData); sample.pluck(20, 0.4) } }
                }
            }
        }
    }
    SetRow { text: hush.t.reader; Seg { options: Theme.readers.map(r => ({ id: r.id, name: hush.t["reader_" + r.id] })); value: look.s.reader; onPicked: id => hush.set("reader", id) } }
    SetRow { text: hush.t.text_size; Seg { options: ["s", "m", "l"].map(i => ({ id: i, name: hush.t["size_" + i] })); value: look.s.size; onPicked: id => hush.set("size", id) } }
    SetRow { text: hush.t.slim; Toggle { checked: look.s.slim; onToggled: hush.set("slim", checked); Accessible.name: hush.t.slim } }
    SetRow { text: hush.t.calm; Toggle { checked: look.s.calm; onToggled: hush.set("calm", checked); Accessible.name: hush.t.calm } }
}
