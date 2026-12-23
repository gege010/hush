import QtQuick
import QtQuick.Window

// The signature: a real string. Sound enters at the left, travels and dies out on the right.
// Flat means nothing is heard. With touch on, the pointer plucks it. It costs nothing while still.
Item {
    id: line
    property real level: 0
    property bool running: false
    property bool off: false
    property bool touch: false
    property string style: Theme.line
    property color ink: off ? Theme.soft : Theme.lamp
    property real weight: 2.5
    readonly property int points: Math.max(24, Math.min(170, Math.round(width / 6)))
    property var y_: []
    property var v_: []
    property real phase: 0
    property real calm: 0
    readonly property bool awake: clock.running
    function reset() { y_ = new Array(points).fill(0); v_ = new Array(points).fill(0); sheet.requestPaint() }
    function pluck(x, push) {
        if (Theme.still) return
        if (y_.length !== points) reset()
        const at = x / width * (points - 1)
        for (let i = 1; i < points - 1; i++) { const d = (i - at) / 6; v_[i] += push * Math.exp(-d * d) * Math.cos(d * 3) }
        clock.start()
    }
    onPointsChanged: reset()
    onInkChanged: sheet.requestPaint()
    onStyleChanged: sheet.requestPaint()
    onRunningChanged: if (running) clock.start()
    onVisibleChanged: if (visible && running) clock.start(); else if (!visible) { clock.stop(); reset() }
    Component.onCompleted: { reset(); if (running && visible) clock.start() }
    Timer {
        id: clock
        interval: Theme.still ? 160 : 40; repeat: true
        onTriggered: {
            if (line.Window.visibility === Window.Minimized) return
            const n = line.points, y = line.y_, v = line.v_
            if (y.length !== n) return line.reset()
            line.calm += (((line.off || !line.running) ? 0 : line.level) - line.calm) * 0.35
            let energy = 0
            for (let pass = 0; pass < 3; pass++) {
                if (line.running) { if (!Theme.still) line.phase += 0.27; y[1] = Math.sin(line.phase) * (0.75 + 0.25 * Math.sin(line.phase * 0.31)) * line.calm }
                for (let i = 1; i < n - 1; i++) v[i] = (v[i] + 0.36 * (y[i - 1] + y[i + 1] - 2 * y[i])) * (0.994 - 0.02 * i / n)
                for (let i = 1; i < n - 1; i++) { y[i] = Math.max(-1, Math.min(1, y[i] + v[i])); energy = Math.max(energy, Math.abs(y[i]), Math.abs(v[i])) }
            }
            sheet.requestPaint()
            if (!line.running && energy < 0.006) { stop(); line.reset() }
        }
    }
    Canvas {
        id: sheet
        anchors.fill: parent
        renderStrategy: Canvas.Threaded
        onPaint: {
            const c = getContext("2d"), n = line.points, y = line.y_, mid = height / 2, reach = mid - line.weight - 1, dx = width / (n - 1)
            c.reset()
            c.lineCap = "round"; c.lineJoin = "round"; c.strokeStyle = line.ink; c.fillStyle = line.ink
            if (y.length !== n || line.off) {
                c.lineWidth = line.weight; if (line.off) c.setLineDash([1, 3])
                c.beginPath(); c.moveTo(line.weight, mid); c.lineTo(width - line.weight, mid); c.stroke(); return
            }
            if (line.style === "bars" || line.style === "dots") {
                const step = Math.max(1, Math.round(7 / dx))
                for (let i = 0; i < n; i += step) {
                    if (line.style === "bars") { const h = Math.max(line.weight, Math.abs(y[i]) * reach * 2); c.beginPath(); c.lineWidth = line.weight; c.moveTo(i * dx, mid - h / 2); c.lineTo(i * dx, mid + h / 2); c.stroke() }
                    else { c.beginPath(); c.arc(i * dx, mid + y[i] * reach, line.weight * (0.6 + Math.abs(y[i])), 0, 7); c.fill() }
                }
                return
            }
            // Silk: threads that lie on one another in silence and open up with sound.
            for (let k = line.style === "silk" ? 4 : 0; k >= 0; k--) {
                const step = k ? 3 : 1          // the pale threads need fewer points
                c.globalAlpha = k ? 0.42 - k * 0.08 : 1
                c.lineWidth = k ? 1 : line.weight
                c.beginPath(); c.moveTo(0, mid)
                let px = 0, py = mid
                for (let i = step; i < n; i += step) {
                    const x = i * dx, at = mid + (y[Math.max(0, i - k * 3)] || 0) * (1 - k * 0.38) * reach
                    c.quadraticCurveTo(px, py, (px + x) / 2, (py + at) / 2)
                    px = x; py = at
                }
                c.lineTo(width, mid); c.stroke()
            }
            c.globalAlpha = 1
        }
    }
    HoverHandler {
        enabled: line.touch
        property real last: -1
        onPointChanged: {
            const p = point.position
            if (last >= 0 && Math.abs(p.y - line.height / 2) < line.height * 0.42) line.pluck(p.x, Math.max(-0.1, Math.min(0.1, (p.y - last) / line.height * 0.5 + (p.x % 2 ? 0.012 : -0.012))))
            last = p.y
        }
        onHoveredChanged: last = -1
    }
}
