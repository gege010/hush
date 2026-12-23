pragma Singleton
import QtQuick

// Tokens. The palette comes from a reading room at night: a green lamp on pale paper.
QtObject {
    property string mode: "system"
    readonly property bool dark: mode === "dark" || (mode === "system" && Application.styleHints.colorScheme === Qt.Dark)
    readonly property color room: dark ? "#18211d" : "#e9eeeb"
    readonly property color paper: dark ? "#202b26" : "#fbfcfb"
    readonly property color lift: dark ? "#2a3731" : "#ffffff"
    readonly property color ink: dark ? "#e8efeb" : "#14211b"
    readonly property color soft: dark ? "#a3b3ab" : "#54645c"
    readonly property color rule: dark ? "#34423b" : "#dbe3df"
    readonly property color lamp: dark ? "#6fd3a7" : "#0b6b4b"
    readonly property color lampInk: dark ? "#0d2119" : "#ffffff"
    readonly property color glow: dark ? "#2b4439" : "#dcebe4"
    readonly property color live: dark ? "#ff8370" : "#c93a22"
    readonly property var voices: dark ? ["#6fd3a7", "#8db8f2", "#e3b862", "#d0a0dd", "#f09a89", "#7fcad6"]
                                       : ["#0b6b4b", "#2c5a9a", "#8a5c0a", "#75427f", "#a1412f", "#1f6b78"]
    function voice(i) { return i < 0 ? soft : voices[i % voices.length] }
    readonly property string family: "Instrument Sans"
    readonly property int small: 12
    readonly property int body: 14
    readonly property int reading: 15
    readonly property int title: 20
    readonly property int display: 34
    property bool still: false          // the system asks for less motion
    readonly property int quick: still ? 0 : 140
}
