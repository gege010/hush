import QtQuick

// Gives a list its rows without losing the place: ticking one task or coming back to a page must not jump to the top.
// It starts at the top only when place changes, such as another folder or another search.
QtObject {
    property Flickable list
    property var rows: []
    property bool on: true              // a hidden list is filled when it is shown again
    property string place: ""
    property string was: ""
    property bool late: true
    onRowsChanged: { late = true; fill() }
    onOnChanged: fill()
    Component.onCompleted: fill()
    function fill() {
        if (!on || !late || !list) return
        const y = place === was ? list.contentY : list.originY
        late = false; was = place
        list.model = rows
        list.forceLayout()
        list.contentY = Math.max(list.originY, Math.min(y, list.originY + list.contentHeight + list.bottomMargin - list.height))
    }
}
