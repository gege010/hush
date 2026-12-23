import QtQuick

// The same line after the meeting: one stroke, coloured by who spoke, flat where it was hushed.
Item {
    id: tl
    property var peaks: []
    property var segments: []
    property var quiet: []
    property real duration: Theme.still ? 0 : 0
    property real position: 0
    signal sought(real seconds)
    implicitHeight: 56
    activeFocusOnTab: true
    Accessible.role: Accessible.Slider
    Accessible.name: hush.t.transcript
    Keys.onLeftPressed: sought(Math.max(0, position - 5))
    Keys.onRightPressed: sought(Math.min(duration, position + 5))
    onPeaksChanged: { base.requestPaint(); heard.requestPaint() }
    onSegmentsChanged: { base.requestPaint(); heard.requestPaint() }
    function stroke(c, w, h, faded) {
        c.reset()
        const n = peaks.length, mid = h / 2
        c.lineWidth = 2; c.lineJoin = "round"; c.lineCap = "round"
        if (!n || !duration) { c.strokeStyle = String(Theme.rule); c.beginPath(); c.moveTo(1, mid); c.lineTo(w - 1, mid); c.stroke(); return }
        const step = 3.2, count = Math.floor(w / step)
        let s = 0, last = null, px = 0, py = mid
        c.beginPath(); c.moveTo(0, mid)
        for (let i = 0; i <= count; i++) {
            const x = i * step, time = x / w * duration
            while (s < segments.length - 1 && segments[s].end < time) s++
            const seg = segments[s], on = seg && time >= seg.start - 0.4 && time <= seg.end + 0.4
            const colour = String(on ? Theme.voice(seg.voice) : Theme.soft)
            if (colour !== last) {
                if (last !== null) { c.strokeStyle = last; c.stroke(); c.beginPath(); c.moveTo(px, py) }
                last = colour
            }
            const v = peaks[Math.min(n - 1, Math.floor(i / count * n))]
            px = x; py = mid + (i % 2 ? 1 : -1) * v * (mid - 3)
            c.lineTo(px, py)
        }
        c.strokeStyle = last; c.stroke()
    }
    Canvas { id: base; anchors.fill: parent; opacity: 0.32; onPaint: tl.stroke(getContext("2d"), width, height, true); onWidthChanged: requestPaint() }
    Item {
        clip: true; height: parent.height
        width: tl.duration ? Math.min(1, tl.position / tl.duration) * tl.width : 0
        Canvas { id: heard; width: tl.width; height: tl.height; onPaint: tl.stroke(getContext("2d"), width, height, false); onWidthChanged: requestPaint() }
    }
    Repeater {
        model: tl.quiet
        Rectangle {
            x: tl.duration ? modelData.start / tl.duration * tl.width : 0; width: Math.max(4, tl.duration ? (modelData.end - modelData.start) / tl.duration * tl.width : 0)
            height: tl.height; color: Theme.paper
            Row { anchors.centerIn: parent; spacing: 4; Repeater { model: Math.max(1, Math.min(60, Math.floor(parent.parent.width / 7))); Rectangle { width: 3; height: 2; radius: 1; color: Theme.soft } } }
        }
    }
    Rectangle { visible: tl.duration > 0; x: Math.min(1, tl.position / Math.max(1, tl.duration)) * tl.width - 1; width: 2; height: parent.height; radius: 1; color: Theme.ink }
    Rectangle { visible: tl.activeFocus; anchors { fill: parent; margins: -4 } radius: 8; color: "transparent"; border { width: 2; color: Theme.lamp } }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onPressed: m => tl.sought(m.x / width * tl.duration); onPositionChanged: m => tl.sought(Math.max(0, Math.min(1, m.x / width)) * tl.duration) }
    Connections { target: Theme; function onDarkChanged() { base.requestPaint(); heard.requestPaint() } }
}
