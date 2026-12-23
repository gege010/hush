import QtQuick

// The voice print of one meeting: its sound, coloured by who spoke. data: [[level, voice], ...]
Canvas {
    id: p
    property var marks: []
    property real swell: 1
    property real weight: 2
    onMarksChanged: requestPaint()
    onSwellChanged: requestPaint()
    onWidthChanged: requestPaint()
    Behavior on swell { NumberAnimation { duration: Theme.still ? 0 : 320; easing.type: Easing.OutBack } }
    Connections { target: Theme; function onNowChanged() { p.requestPaint() } function onLampChanged() { p.requestPaint() } }
    onPaint: {
        const c = getContext("2d"), n = marks.length, mid = height / 2
        c.reset(); c.lineWidth = weight; c.lineCap = "round"; c.lineJoin = "round"
        if (!n) { c.strokeStyle = Qt.alpha(Theme.soft, 0.5); c.beginPath(); c.moveTo(weight, mid); c.lineTo(width - weight, mid); c.stroke(); return }
        const dx = (width - 2 * weight) / n
        let px = weight, py = mid
        for (let i = 0; i < n; i++) {
            const x = weight + (i + 1) * dx, y = i === n - 1 ? mid : mid + (i % 2 ? 1 : -1) * Math.min(1, marks[i][0] * swell) * (mid - weight)
            c.strokeStyle = Theme.voice(marks[i][1]); c.beginPath(); c.moveTo(px, py); c.bezierCurveTo(px + dx * 0.5, py, x - dx * 0.5, y, x, y); c.stroke()
            px = x; py = y
        }
    }
}
