import QtQuick
import QtQuick.Templates as T

Flickable {
    id: home
    signal showAll()
    signal setup()
    signal importFile()
    contentHeight: col.height + 40
    boundsBehavior: Flickable.StopAtBounds
    T.ScrollBar.vertical: Bar {}
    property var pick: ({ mics: [], speakers: [], mic: "", speaker: "" })
    function refresh() { pick = hush.devices() }
    Component.onCompleted: refresh()
    onVisibleChanged: if (visible) refresh()
    Column {
        id: col
        width: home.width
        Item { width: 1; height: Math.max(36, home.height * 0.09) }
        Column {
            x: 48; width: parent.width - 96; spacing: 12
            Label { text: hush.t.quiet_title; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.display; font.weight: Font.Medium; font.letterSpacing: -0.7 }
            Label { text: hush.t.quiet_body; width: Math.min(parent.width, 560); wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.reading; lineHeight: 1.35 }
        }
        // The line runs from the edge of the window through the button that wakes it.
        Item {
            width: parent.width; height: 124
            QuietLine { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 60; weight: 2.5 }
            Btn { x: 48; anchors.verticalCenter: parent.verticalCenter; big: true; kind: "filled"; icon_: "mic"; text: hush.t.record; onClicked: hush.record("", "") }
        }
        Flow {
            x: 48; width: parent.width - 96; spacing: 6
            Repeater {
                model: [{ key: "mic", label: hush.t.microphone, icon: "mic", items: home.pick.mics, value: home.pick.mic }, { key: "speaker", label: hush.t.call_audio, icon: "people", items: home.pick.speakers, value: home.pick.speaker }]
                Row {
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
        Rectangle {
            visible: !hush.setup.ready
            x: 48; width: parent.width - 96; height: visible ? 64 : 0; radius: 14; color: Theme.glow
            Label { x: 20; anchors.verticalCenter: parent.verticalCenter; text: hush.setup.busy ? hush.t.s_loading + "  " + Math.round(hush.setup.progress * 100) + "%" : hush.t.setup_banner; font.weight: Font.DemiBold }
            Btn { anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter } text: hush.t.setup_open; kind: "filled"; onClicked: home.setup() }
        }
        Item { width: 1; height: 30 }
        Column {
            visible: hush.upcoming.length > 0
            x: 34; width: parent.width - 68; spacing: 2; bottomPadding: 26
            Label { x: 14; text: hush.t.upcoming; font.pixelSize: 17; font.weight: Font.DemiBold; bottomPadding: 8 }
            Repeater {
                model: hush.upcoming
                Item {
                    width: parent.width; height: 50
                    Label { x: 14; width: 110; text: modelData.day + "  " + modelData.time; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
                    Label { x: 130; width: parent.width - 340; text: modelData.title; font.pixelSize: 15; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                    Btn { visible: !!modelData.link; anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } text: hush.t.join_record; kind: "soft"; onClicked: hush.join(modelData.link, modelData.title) }
                }
            }
        }
        Item {
            x: 34; width: parent.width - 68; height: 40
            Label { x: 14; text: hush.t.recent; font.pixelSize: 17; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                Btn { text: hush.t.import; icon_: "file"; onClicked: home.importFile() }
                Btn { text: hush.t.see_all; visible: hush.recent.length > 0; onClicked: home.showAll() }
            }
        }
        Column {
            x: 34; width: parent.width - 68
            Repeater { model: hush.recent; MeetingRow { width: parent.width; m: modelData } }
            Label { visible: !hush.recent.length; x: 14; topPadding: 10; text: hush.t.empty_home; color: Theme.soft }
        }
    }
}
