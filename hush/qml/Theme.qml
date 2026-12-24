pragma Singleton
import QtQuick
import "rooms.js" as Rooms

// Tokens. A theme is a room (rooms.js) seen by day or by night, with one lamp in it.
QtObject {
    id: theme
    property string mode: "system"
    property string room_: "library"
    property string hue: ""             // the user's own lamp colour, 0 to 359, or empty for the room's
    property string line: "silk"
    property string reader: "sans"
    property string size: "m"
    property bool still: false          // less motion: asked for by the system or in Settings
    readonly property bool dark: mode === "dark" || (mode === "system" && Application.styleHints.colorScheme === Qt.Dark)
    readonly property var names: Object.keys(Rooms.ROOMS)
    function look(name, night) { return (Rooms.ROOMS[name] || Rooms.ROOMS.library)[night ? "dark" : "light"] }
    function tint(h, night) {           // every hue ends up equally readable
        let l = night ? 0.6 : 0.46, c = Qt.hsla(h / 360, night ? 0.75 : 0.72, l, 1)
        const light = x => 0.2126 * Math.pow(x.r, 2.2) + 0.7152 * Math.pow(x.g, 2.2) + 0.0722 * Math.pow(x.b, 2.2)
        while (night ? light(c) < 0.42 && l < 0.95 : light(c) > 0.115 && l > 0.08) { l += night ? 0.01 : -0.01; c = Qt.hsla(h / 360, night ? 0.75 : 0.72, l, 1) }
        return c
    }
    readonly property var now: look(room_, dark)
    property color room: now.room
    property color paper: now.paper
    readonly property color lift: now.lift
    readonly property color ink: now.ink
    readonly property color soft: now.soft
    readonly property color rule: now.rule
    readonly property color lamp: hue === "" ? now.lamp : tint(parseInt(hue), dark)
    readonly property color lampInk: dark ? "#10141a" : "#ffffff"
    readonly property color glow: Qt.tint(now.paper, Qt.alpha(lamp, dark ? 0.17 : 0.12))
    readonly property color live: dark ? "#ff8370" : "#c93a22"
    readonly property color danger: "#b3321c"
    Behavior on room { ColorAnimation { duration: theme.still ? 0 : 260 } }
    Behavior on paper { ColorAnimation { duration: theme.still ? 0 : 260 } }
    // The first voice takes the lamp colour, so any other voice too close to it is left out.
    readonly property var voices: [lamp].concat((dark ? ["#8db8f2", "#e3b862", "#d0a0dd", "#7fd6b4", "#f09a89", "#b9d36c"] : ["#2c5a9a", "#8a5c0a", "#75427f", "#1f6f55", "#a1412f", "#566b14"]).filter(c => {
        const gap = Math.abs(Qt.color(c).hslHue - lamp.hslHue)
        return lamp.hslSaturation < 0.1 || Math.min(gap, 1 - gap) > 0.075
    }))
    function voice(i) { return i < 0 ? soft : voices[i % voices.length] }
    readonly property string family: "Instrument Sans"
    // The face for long reading. Only faces the system has are offered in Settings.
    readonly property var readers: [{ id: "sans", face: family }, { id: "serif", face: "Sitka Text" }, { id: "book", face: "Georgia" }, { id: "system", face: "Segoe UI Variable Text" }].filter(r => r.id === "sans" || Qt.fontFamilies().indexOf(r.face) >= 0)
    readonly property string readingFamily: { for (const r of readers) if (r.id === reader) return r.face; return family }
    readonly property real scale_: size === "s" ? 0.93 : size === "l" ? 1.13 : 1
    function px(n) { return Math.round(n * scale_) }
    readonly property int small: px(12)
    readonly property int body: px(14)
    readonly property int reading: px(15)
    readonly property int title: px(20)
    readonly property int heading: px(28)
    readonly property int display: px(44)
    readonly property int quick: still ? 0 : 140
    readonly property int glide: still ? 0 : 170
    readonly property color wash: Qt.alpha(ink, dark ? 0.08 : 0.05)          // under the pointer
    readonly property int bar: 44
}
