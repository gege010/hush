import QtQuick

// The signature: sound enters at the left as a wave and settles into silence on the right.
// Flat means nothing is being heard.
Canvas {
    id: line
    property real level: 0
    property bool running: false
    property bool off: false
    property color ink: off ? Theme.soft : Theme.lamp
    property real weight: 2.5
    property var past: []
    property real phase: 0
    property real calm: 0
    renderStrategy: Canvas.Threaded
    onInkChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onRunningChanged: if (running) clock.start()
    Timer {
        id: clock
        interval: 33; repeat: true; running: line.running && line.visible
        onTriggered: {
            if (!Theme.still) line.phase += 0.34
            line.calm += (((line.off || !line.running) ? 0 : line.level) - line.calm) * 0.35
            const next = line.past.slice(0, 89)
            next.unshift(line.calm)
            line.past = next
            line.requestPaint()
            if (!line.running && next.every(v => v < 0.004)) { line.past = []; line.requestPaint(); stop() }
        }
    }
    onPaint: {
        const c = getContext("2d"), mid = height / 2
        c.reset()
        c.lineWidth = weight; c.lineCap = "round"; c.lineJoin = "round"; c.strokeStyle = ink
        if (off) c.setLineDash([1, 3])
        c.beginPath()
        c.moveTo(weight, mid)
        if (past.length) {
            for (let x = weight; x <= width - weight; x += 3) {
                const t = x / width, at = t * (past.length - 1), i = Math.floor(at)
                const loud = past[i] + ((past[i + 1] || 0) - past[i]) * (at - i)
                const settle = Math.pow(1 - t, 1.25) * Math.min(1, x / 26)
                c.lineTo(x, mid + Math.sin(x * 0.085 - phase) * (0.72 + 0.28 * Math.sin(x * 0.031 - phase * 0.4)) * loud * settle * (mid - weight))
            }
        } else c.lineTo(width - weight, mid)
        c.stroke()
    }
}
