import QtQuick

Item {
    id: r
    property var m: ({})
    width: parent ? parent.width : 600
    height: r.m.note ? 86 : 66
    Column {
        anchors.verticalCenter: parent.verticalCenter; spacing: 3; width: parent.width - 260
        Label { text: r.m.name; font.pixelSize: Theme.reading; font.weight: Font.DemiBold; width: parent.width }
        Label { text: r.m.size + "   " + (r.m.kind === "notes" || r.m.kind === "speech" ? r.m.fit : r.m.license); color: Theme.soft; font.pixelSize: Theme.px(13); width: parent.width }
        Label { visible: !!r.m.note; text: r.m.note || ""; color: Theme.soft; font.pixelSize: Theme.px(13); width: parent.width + 60 }
    }
    Row {
        anchors { right: parent.right; verticalCenter: parent.verticalCenter }
        spacing: 4
        Label { visible: r.m.busy; text: Math.round(r.m.progress * 100) + "%"; font.weight: Font.DemiBold; color: Theme.lamp; anchors.verticalCenter: parent.verticalCenter; rightPadding: 6 }
        Btn { visible: r.m.busy; icon_: "stop"; tip: hush.t.stop; onClicked: hush.cancelDownload(r.m.id) }
        Btn { visible: !r.m.installed && !r.m.busy; text: hush.t.download; kind: "soft"; onClicked: hush.download(r.m.id) }
        Label { visible: r.m.used; text: hush.t.in_use; color: Theme.lamp; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter; rightPadding: 12 }
        Btn { visible: r.m.installed && !r.m.used && (r.m.kind === "notes" || r.m.kind === "speech"); text: hush.t.use; kind: "soft"; onClicked: hush.useModel(r.m.id) }
        Btn { visible: r.m.installed && !r.m.used && r.m.kind !== "engine"; icon_: "trash"; tip: hush.t.remove; onClicked: hush.removeModel(r.m.id) }
    }
    Rectangle { visible: r.m.busy; anchors.bottom: parent.bottom; height: 2; width: parent.width * (r.m.progress || 0); color: Theme.lamp }
    Rectangle { visible: !r.m.busy; anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.rule }
}
