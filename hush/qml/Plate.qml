import QtQuick

// The one highlight of a group. It glides to the item it marks (to), so nothing can stay lit behind it.
// It appears in place: it only travels between two items, never from nowhere.
Rectangle {
    id: plate
    property Item to: null
    property real inset: 0
    property bool ready: false
    property Item last: null
    readonly property Item on: to || last
    readonly property Item box: on ? on.parent : null          // gone for a moment when a list is rebuilt
    x: box ? on.x + box.x + inset : 0
    y: box ? on.y + box.y + inset : 0
    width: on ? on.width - 2 * inset : 0
    height: on ? on.height - 2 * inset : 0
    opacity: to ? 1 : 0
    onToChanged: { if (!to) ready = false; else { last = to; Qt.callLater(() => plate.ready = plate.to !== null) } }
    Behavior on x { enabled: plate.ready && !Theme.still; NumberAnimation { duration: Theme.glide; easing.type: Easing.OutCubic } }
    Behavior on y { enabled: plate.ready && !Theme.still; NumberAnimation { duration: Theme.glide; easing.type: Easing.OutCubic } }
    Behavior on width { enabled: plate.ready && !Theme.still; NumberAnimation { duration: Theme.glide; easing.type: Easing.OutCubic } }
    Behavior on opacity { NumberAnimation { duration: Theme.quick } }
}
