import QtQuick

Text {
    color: Theme.ink
    font { family: Theme.family; pixelSize: Theme.body; features: ({ "tnum": 1 }) }
    elide: Text.ElideRight
    linkColor: Theme.lamp
}
