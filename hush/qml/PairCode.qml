import QtQuick

Column {
    spacing: 10
    Label { text: hush.t.pair_body; width: parent.width; wrapMode: Text.Wrap; lineHeight: 1.35 }
    Label { text: hush.pairing.code; width: parent.width; elide: Text.ElideMiddle; font.weight: Font.DemiBold }
    Flow { width: parent.width; spacing: 6; Btn { text: hush.t.copy; icon_: "copy"; kind: "soft"; onClicked: hush.copy(hush.pairing.code) } Btn { text: hush.t.open_extension; onClicked: hush.showExtension() } }
}
