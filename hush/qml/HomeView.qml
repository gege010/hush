import QtQuick
import QtQuick.Templates as T

Flickable {
    acceptedButtons: Qt.NoButton
    id: home
    signal showAll()
    signal setup()
    signal importFile()
    contentHeight: col.height + 32
    boundsBehavior: Flickable.StopAtBounds
    T.ScrollBar.vertical: Bar {}
    property var pick: ({ mics: [], speakers: [], mic: "", speaker: "" })
    function refresh() { pick = hush.devices() }
    Component.onCompleted: refresh()
    Connections { target: hush; function onDevicesChanged() { home.refresh() } }
    onVisibleChanged: if (visible) { refresh(); greet.restart() }
    // One soft pluck on arrival, so people discover that the line is alive.
    Timer { id: greet; interval: 420; running: true; onTriggered: if (home.visible) string.pluck(string.width * 0.36, 0.16) }
    Column {
        id: col
        width: home.width
        Item { width: 1; height: Math.max(28, home.height * 0.06) }
        Column {
            x: 48; width: parent.width - 96; spacing: 6
            Label { text: hush.t.quiet_title; font.pixelSize: Theme.display; font.weight: Font.Medium; font.letterSpacing: -1.4 }
            Label { text: hush.t.quiet_body; width: Math.min(parent.width, 560); wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.px(16); lineHeight: 1.35 }
        }
        // The string runs through the whole room. Pressing record sets it going.
        Item {
            width: parent.width; height: Math.max(170, Math.min(250, home.height * 0.3))
            QuietLine { id: string; anchors.fill: parent; touch: true; weight: 2.5 }
            Btn { x: 48; anchors.verticalCenter: parent.verticalCenter; big: true; implicitHeight: 56; kind: "filled"; icon_: "mic"; text: hush.t.record; onClicked: hush.record("", "") }
        }
        Flow {
            x: 40; width: parent.width - 88; spacing: 6
            Repeater {
                model: [{ key: "mic", label: hush.t.microphone, icon: "mic", items: home.pick.mics, value: home.pick.mic }, { key: "speaker", label: hush.t.call_audio, icon: "people", items: home.pick.speakers, value: home.pick.speaker }]
                Row {
                    leftPadding: 8
                    Icon { name: modelData.icon; tint: Theme.soft; size: 17; anchors.verticalCenter: parent.verticalCenter }
                    Pick {
                        bare: true; value: modelData.value || "-"
                        options: modelData.items.map(n => ({ id: n, name: n })).concat([{ id: "-", name: modelData.label + ": " + hush.t.none }])
                        Accessible.description: modelData.label
                        onPicked: id => { hush.set(modelData.key, id); home.refresh() }
                    }
                }
            }
        }
        Item { width: 1; height: 24 }
        Rectangle {
            visible: !hush.setup.ready
            x: 48; width: parent.width - 96; height: visible ? 64 : 0; radius: 14; color: Theme.glow
            Label { x: 20; anchors.verticalCenter: parent.verticalCenter; text: hush.setup.busy ? hush.t.s_loading + "  " + Math.round(hush.setup.progress * 100) + "%" : hush.t.setup_banner; font.weight: Font.DemiBold }
            Btn { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } text: hush.t.setup_open; kind: "filled"; onClicked: home.setup() }
        }
        Column {
            visible: hush.upcoming.length > 0
            x: 34; width: parent.width - 68; spacing: 2; bottomPadding: 22
            Label { x: 14; text: hush.t.upcoming; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; bottomPadding: 6 }
            Repeater {
                model: hush.upcoming
                Item {
                    width: parent.width; height: 48
                    Label { x: 14; width: 110; text: modelData.day + "  " + modelData.time; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
                    Label { x: 130; width: parent.width - 340; text: modelData.title; font.pixelSize: Theme.px(15); font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                    Btn { visible: !!modelData.link; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } text: hush.t.join_record; kind: "soft"; onClicked: hush.join(modelData.link, modelData.title) }
                }
            }
        }
        Item {
            x: 34; width: parent.width - 68; height: 44
            Label { x: 14; text: hush.t.recent; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                Btn { text: hush.t.import; icon_: "file"; onClicked: home.importFile() }
                Btn { text: hush.t.see_all; visible: hush.recent.length > 0; onClicked: home.showAll() }
            }
        }
        Row {
            id: shelf
            readonly property int across: Math.max(2, Math.min(5, Math.floor((width + 20) / 270)))
            x: 48; width: parent.width - 96; spacing: 20; topPadding: 4
            Repeater { model: hush.recent.slice(0, shelf.across); Cover { width: (shelf.width - (shelf.across - 1) * 20) / shelf.across; m: modelData } }
        }
        Label { visible: !hush.recent.length; x: 48; topPadding: 4; text: hush.t.empty_home; color: Theme.soft }
    }
}
