import QtQuick
import QtQuick.Dialogs
import QtQuick.Templates as T
import QtMultimedia
import QtQuick.Window

Item {
    id: v
    readonly property var m: hush.meeting
    readonly property var segs: hush.segments
    readonly property bool working: hush.work.uid === m.id && hush.work.kind !== ""
    readonly property bool writing: working && hush.work.kind === "writing"
    property bool editing: false
    property int panel: 0
    property real position: 0
    property bool playing: false
    property real speed: 1
    property string openId: ""
    property string only: ""            // show one speaker
    property bool aside: true
    property real cut: 0.57
    readonly property var shares: {
        const g = segs, sum = {}; let all = 0
        for (const s of g) { if (!s.speaker) continue; const d = Math.max(0.5, s.end - s.start); sum[s.speaker] = (sum[s.speaker] || 0) + d; all += d }
        return (m.speakers || []).map((n, i) => ({ name: n, voice: i, part: all ? sum[n] / all : 0 }))
    }
    // Finding words in the transcript
    property bool finding: false
    property int hit: 0
    readonly property string needle: finding ? seek_.text.trim().toLowerCase() : ""
    readonly property var hits: { const out = []; if (needle) { const g = segs; for (let i = 0; i < g.length; i++) if (g[i].text.toLowerCase().indexOf(needle) >= 0) out.push(i) } return out }
    onNeedleChanged: { hit = 0; Qt.callLater(reveal) }
    onHitsChanged: hit = Math.max(0, Math.min(hit, hits.length - 1))          // a corrected line may drop out, the place stays
    function reveal() { if (hits.length > hit) lines.positionViewAtIndex(hits[hit], ListView.Center) }
    function step(by) { if (!hits.length) return; hit = (hit + by + hits.length) % hits.length; reveal() }
    function find(words) { aside = true; panel = 0; finding = true; if (words !== undefined) seek_.text = words; seek_.forceActiveFocus(); seek_.selectAll() }
    function lit(text) {
        const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;")
        let out = "", from = 0
        const low = text.toLowerCase()
        if (low.length !== text.length) return esc(text)
        for (let at = low.indexOf(needle); at >= 0; at = low.indexOf(needle, from)) { out += esc(text.slice(from, at)) + '<span style="background-color:' + Theme.lamp + ';color:' + Theme.lampInk + '">' + esc(text.slice(at, at + needle.length)) + "</span>"; from = at + needle.length }
        return out + esc(text.slice(from))
    }
    // Space and the arrows play and skip, unless something else has the keyboard.
    readonly property Item keys: v.Window.activeFocusItem
    readonly property bool free: visible && !!m.has_audio && !(keys && (keys.visualFocus || keys.cursorPosition !== undefined))
    Shortcut { sequence: "Space"; enabled: v.free; onActivated: v.playing ? v.pause() : v.play() }
    Shortcut { sequence: "Left"; enabled: v.free; onActivated: v.seek(Math.max(0, v.position - 5)) }
    Shortcut { sequence: "Right"; enabled: v.free; onActivated: v.seek(Math.min(v.m.duration, v.position + 5)) }
    signal gone()
    // Another meeting may open while something is half typed: by a link, a notification, or a call that ended.
    function settle() {
        if (!openId) return
        if (editing) { editing = false; hush.setNotes(openId, editor.text) }
        if (title.activeFocus) hush.setTitle(openId, title.text)
    }
    function leave() {
        const id = openId, words = editing ? editor.text : null, name = title.activeFocus ? title.text : ""
        editing = false
        for (const d of [remove, erase, rename, word, folder, fix, again, jot, when, pair]) d.close()
        menu.close(); save.close()
        if (id && (words !== null || name)) Qt.callLater(() => { if (words !== null) hush.setNotes(id, words); if (name) hush.setTitle(id, name) })
    }
    onMChanged: if (m.id !== openId) { leave(); openId = m.id || ""; stop(); position = 0; editing = false; only = ""; finding = false; seek_.text = ""; title.text = m.raw_title || ""; if (!m.id) gone() } else if (!title.activeFocus) title.text = m.raw_title || ""
    onPanelChanged: if (panel === 1) hush.setScope("")

    // Both tracks play together, so nothing has to be mixed to disk.
    Instantiator { id: players; model: v.m.audio || []; delegate: MediaPlayer { source: modelData; audioOutput: AudioOutput {} playbackRate: v.speed }
        onObjectRemoved: (i, p) => { p.stop(); p.source = "" } }          // lets go of the file at once
    function each(f) { for (let i = 0; i < players.count; i++) if (players.objectAt(i)) f(players.objectAt(i)) }
    function play() { if (!players.count) return; if (position >= m.duration - 0.2) position = 0; each(p => { p.position = position * 1000; p.play() }); playing = true }
    function pause() { each(p => p.pause()); playing = false }
    function stop() { each(p => p.stop()); playing = false }
    function seek(s) { position = s; each(p => p.position = s * 1000); const i = lineAt(s); if (i >= 0) lines.positionViewAtIndex(i, ListView.Center) }
    function lineAt(s) { const g = segs; let found = -1; for (let i = 0; i < g.length && g[i].start <= s + 0.3; i++) found = i; return found }
    readonly property int spokenLine: position > 0 || playing ? lineAt(position) : -1
    Timer { interval: 60; repeat: true; running: v.playing; onTriggered: { const p = players.objectAt(0); if (!p) return v.playing = false; v.position = Math.min(v.m.duration, p.position / 1000); if (p.playbackState === MediaPlayer.StoppedState) v.playing = false } }
    onSpokenLineChanged: if (playing && spokenLine >= 0 && !lines.moving) lines.positionViewAtIndex(spokenLine, ListView.Contain)
    Connections { target: hush; function onSeek(s) { v.panel = 0; Qt.callLater(() => { v.seek(s); v.play() }) } }

    TextInput {
        id: title
        x: 48; y: 26; width: parent.width - 360; clip: true; readOnly: !!v.m.binned
        color: Theme.ink; selectionColor: Theme.glow; selectedTextColor: Theme.ink; selectByMouse: true
        font { family: Theme.family; pixelSize: Theme.heading; weight: Font.Medium; letterSpacing: -0.5 }
        Accessible.name: hush.t.rename
        onEditingFinished: { hush.setTitle(v.m.id, text); if (!text.trim()) text = v.m.raw_title || "" }
    }
    Row {
        x: 48; y: 68; spacing: 16
        Label { text: (v.m.day || "") + "  " + (v.m.time || ""); color: Theme.soft }
        Label { visible: !!text; text: v.m.length || ""; color: Theme.soft }
        Label { visible: !!text; text: v.m.platform || ""; color: Theme.soft }
        Label { visible: !!text; text: v.m.folder || ""; color: Theme.lamp }
    }
    Row {
        anchors { right: parent.right; rightMargin: 34; top: parent.top; topMargin: 28 }
        spacing: 2
        Btn { visible: v.editing; text: hush.t.done; kind: "filled"; onClicked: { hush.setNotes(v.m.id, editor.text); v.editing = false } }
        Btn { visible: !v.editing && !!v.m.notes && !v.writing; icon_: "copy"; tip: hush.t.copy; onClicked: hush.copyMeeting(false) }
        Btn { visible: !v.editing && !v.writing && !v.m.binned; icon_: "edit"; tip: hush.t.edit; onClicked: { editor.text = v.m.notes; v.editing = true; editor.edit.forceActiveFocus() } }
        Btn { icon_: "export"; tip: hush.t.export; onClicked: save.open() }
        Btn { icon_: "side"; tip: hush.t.show_panel; checked: v.aside; rotation: 180; onClicked: v.aside = !v.aside }
        Btn { id: more; visible: !v.m.binned; icon_: "more"; tip: hush.t.more; onClicked: menu.opened ? menu.close() : menu.open()
            Sheet {
                id: menu
                x: more.width - width; y: more.height + 6; width: 262
                contentItem: Column {
                    MenuRow { width: 250; icon_: "edit"; text: v.m.notes ? hush.t.rewrite_notes : hush.t.write_notes; enabled: !v.m.busy; onClicked: { menu.close(); hush.writeNotes(v.m.id) } }
                    MenuRow { width: 250; visible: !!v.m.can_undo; icon_: "undo"; text: hush.t.undo_notes; enabled: !v.m.busy; onClicked: { menu.close(); hush.undoNotes(v.m.id) } }
                    MenuRow { width: 250; visible: v.segs.length > 0; icon_: "search"; text: hush.t.fix_word; enabled: !v.m.busy; onClicked: { menu.close(); word.open() } }
                    MenuRow { width: 250; visible: !!v.m.has_audio; icon_: "mic"; text: v.segs.length ? hush.t.transcribe_again : hush.t.transcribe; enabled: !v.m.busy; onClicked: { menu.close(); v.segs.length ? again.open() : hush.transcribe(v.m.id) } }
                    MenuRow { width: 250; visible: !hush.recording.on && v.m.duration + v.segs.length > 0; icon_: "mic"; text: hush.t.go_on; enabled: !v.m.busy; onClicked: { menu.close(); v.stop(); v.each(p => p.source = ""); hush.goOn(v.m.id) } }
                    MenuRow { width: 250; visible: !v.m.jottings; icon_: "plus"; text: hush.t.add_own; onClicked: { menu.close(); jot.open() } }
                    Rectangle { width: 250; height: 1; color: Theme.rule }
                    MenuRow { width: 250; visible: v.segs.length > 0; icon_: "copy"; text: hush.t.copy_transcript; onClicked: { menu.close(); hush.copyMeeting(true) } }
                    MenuRow { width: 250; visible: !!hush.settings.can_link; icon_: "link"; text: hush.t.copy_link; onClicked: { menu.close(); hush.copyLink() } }
                    MenuRow { width: 250; icon_: "calendar"; text: hush.t.change_date; onClicked: { menu.close(); when.open() } }
                    MenuRow { width: 250; icon_: "folder"; text: hush.t.move_to; onClicked: { menu.close(); folder.open() } }
                    MenuRow { width: 250; visible: !!v.m.has_audio; icon_: "file"; text: hush.t.show_files; onClicked: { menu.close(); hush.showFiles(v.m.id) } }
                    MenuRow { width: 250; icon_: "trash"; danger: true; text: hush.t.to_bin; enabled: !v.m.busy; onClicked: { menu.close(); v.stop(); v.each(p => p.source = ""); hush.remove(v.m.id) } }
                }
            }
        }
    }
    Item {
        id: strip
        visible: !!v.m.has_audio && v.m.duration > 0
        anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 104; leftMargin: 48; rightMargin: 48 }
        height: visible ? 64 : 0
        Btn { id: playBtn; width: 44; height: 44; kind: "soft"; icon_: v.playing ? "pause" : "play"; tip: v.playing ? hush.t.pause : hush.t.play; anchors.verticalCenter: parent.verticalCenter; onClicked: v.playing ? v.pause() : v.play() }
        TimeLine { anchors { left: playBtn.right; right: rate.left; leftMargin: 16; rightMargin: 14; verticalCenter: parent.verticalCenter } peaks: v.m.peaks || []; segments: v.segs; quiet: v.m.quiet || []; duration: v.m.duration || 0; position: v.position; marks: v.m.marks || []; only: v.only; onSought: s => v.seek(s) }
        Btn { id: rate; width: 52; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: v.speed + "×"; onClicked: v.speed = v.speed === 1 ? 1.5 : v.speed === 1.5 ? 2 : 1 }
    }
    // Who spoke, and how much. Press a name to follow one voice.
    Row {
        id: cast
        visible: v.shares.length > 1
        x: strip.visible ? 104 : 42; y: strip.visible ? 170 : 100; spacing: 2; height: visible ? 34 : 0; z: 2
        Repeater {
            model: v.shares
            Btn {
                implicitHeight: 30; checked: v.only === modelData.name; tip: hush.t.talk_share
                opacity: !v.only || v.only === modelData.name ? 1 : 0.45
                text: modelData.name + "  " + Math.round(modelData.part * 100) + "%"; tone: Theme.voice(modelData.voice)
                onClicked: v.only = v.only === modelData.name ? "" : modelData.name
            }
        }
    }
    Item {
        id: split
        z: -1
        anchors { fill: parent; topMargin: (strip.visible ? 178 : 112) + (cast.visible ? 34 : 0) }
        readonly property int half: v.aside ? Math.round(width * v.cut) : width
        // Notes -----------------------------------------------------------
        Flickable {
            acceptedButtons: Qt.NoButton
            id: page
            visible: !v.editing
            x: v.aside ? 48 : Math.max(48, (parent.width - 760) / 2); width: Math.min(760, split.half - 72); height: parent.height
            contentHeight: body.height + 40; clip: true
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: Bar {}
            Column {
                id: body
                width: page.width - 16
                spacing: 0
                Rectangle {
                    visible: !!v.m.binned
                    width: parent.width; height: visible ? Math.max(binText.implicitHeight, 34) + 28 : 0; radius: 12; color: Theme.glow
                    Label { id: binText; x: 16; anchors.verticalCenter: parent.verticalCenter; width: parent.width - binRow.width - 40; wrapMode: Text.Wrap; text: hush.t.bin_note; lineHeight: 1.25 }
                    Row { id: binRow; anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } spacing: 4
                        Btn { text: hush.t.erase_now; tone: Theme.live; onClicked: remove.open() }
                        Btn { text: hush.t.restore; kind: "filled"; onClicked: hush.restore(v.m.id) } }
                }
                Rectangle {
                    visible: !!v.m.stale && !v.working && !v.m.binned
                    width: parent.width; height: visible ? staleText.implicitHeight + 28 : 0; radius: 12; color: Theme.glow
                    Label { id: staleText; x: 16; y: 14; width: parent.width - 160; wrapMode: Text.Wrap; text: hush.t.stale; lineHeight: 1.25 }
                    Btn { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } text: hush.t.rewrite_notes; kind: "filled"; onClicked: hush.writeNotes(v.m.id) }
                }
                Column {
                    visible: !!v.m.busy
                    width: parent.width; spacing: 12; bottomPadding: 18
                    Row {
                        spacing: 12
                        Label { text: v.working ? hush.work.label : v.m.recording ? hush.t.s_recording : hush.t.s_waiting; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; color: Theme.lamp; anchors.verticalCenter: parent.verticalCenter }
                        Label { visible: v.working && hush.work.progress > 0.01; text: Math.round(hush.work.progress * 100) + "%"; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
                        Btn { visible: !v.m.recording; text: hush.t.stop; onClicked: v.working ? hush.stopWork() : hush.leaveQueue(v.m.id) }
                    }
                    Rectangle { visible: v.working && hush.work.progress > 0; width: parent.width; height: 2; radius: 1; color: Theme.rule; Rectangle { width: parent.width * hush.work.progress; height: 2; radius: 1; color: Theme.lamp; Behavior on width { NumberAnimation { duration: Theme.still ? 0 : 300 } } } }
                    Label { visible: v.writing; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.MarkdownText; text: v.writing ? hush.work.preview : ""; font.family: Theme.readingFamily; font.pixelSize: Theme.px(16); lineHeight: 1.4 }
                }
                Column {
                    visible: !v.m.notes && !v.m.busy && !v.m.binned
                    width: parent.width; spacing: 10; topPadding: 8
                    Label { text: hush.t.empty_notes; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold }
                    Label { width: Math.min(420, parent.width); text: hush.t.empty_notes_body; wrapMode: Text.Wrap; color: Theme.soft; lineHeight: 1.35 }
                    Row {
                        topPadding: 8; spacing: 6
                        Btn { visible: v.segs.length > 0; text: hush.t.write_notes; kind: "filled"; onClicked: hush.writeNotes(v.m.id) }
                        Btn { visible: !!v.m.has_audio && !v.segs.length; text: hush.t.transcribe; kind: "filled"; onClicked: hush.transcribe(v.m.id) }
                        Pick { bare: true; options: hush.templates; value: hush.settings.template; onPicked: id => hush.set("template", id) }
                    }
                }
                Repeater {
                    model: v.writing ? [] : (v.m.blocks || [])
                    Item {
                        id: block
                        width: body.width
                        readonly property bool head: modelData.kind === "h1" || modelData.kind === "h2"
                        readonly property int nth: { let n = -1; for (let i = 0; i <= index; i++) if (v.m.blocks[i] && v.m.blocks[i].kind === "task") n++; return n }
                        height: words.implicitHeight + (head ? 34 : 10)
                        Rectangle { visible: modelData.kind === "bullet"; x: 3; y: words.y + 10; width: 8; height: 2; radius: 1; color: Theme.lamp }
                        Tick { visible: modelData.kind === "task"; x: 0; y: words.y + 1; on: modelData.done; onToggled: on => hush.checkTask(v.m.id, block.nth, on); Accessible.name: words.text }
                        Label {
                            id: words
                            x: modelData.kind === "bullet" ? 20 : modelData.kind === "task" ? 32 : 0
                            y: block.head ? 26 : 4
                            width: parent.width - x
                            text: modelData.text.replace(/MUTED/g, String(Theme.lamp))
                            textFormat: Text.RichText; wrapMode: Text.Wrap
                            font.family: Theme.readingFamily
                            font.pixelSize: block.head ? Theme.px(19) : index === 0 && modelData.kind === "p" ? Theme.px(18) : Theme.px(16)
                            font.weight: block.head ? Font.DemiBold : Font.Normal
                            lineHeight: block.head ? 1.1 : 1.4
                            color: modelData.done ? Theme.soft : Theme.ink
                            onLinkActivated: l => { v.panel = 0; v.seek(parseFloat(l.split(":")[1])); v.play() }
                            HoverHandler { cursorShape: words.hoveredLink ? Qt.PointingHandCursor : Qt.ArrowCursor }
                        }
                    }
                }
                Column {
                    visible: !!v.m.jottings
                    width: parent.width; topPadding: 28; spacing: 8
                    Row { spacing: 4
                        Label { text: hush.t.my_notes; font.pixelSize: Theme.px(18); font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                        Btn { visible: !v.m.binned; icon_: "edit"; tip: hush.t.edit; onClicked: jot.open(); anchors.verticalCenter: parent.verticalCenter } }
                    Label { id: own; text: (v.m.jot_html || "").replace(/MUTED/g, String(Theme.lamp)); textFormat: Text.RichText; width: parent.width; wrapMode: Text.Wrap; font.family: Theme.readingFamily; font.pixelSize: Theme.px(16); lineHeight: 1.4; color: Theme.soft
                        onLinkActivated: l => { v.panel = 0; v.seek(parseFloat(l.split(":")[1])); v.play() }
                        HoverHandler { cursorShape: own.hoveredLink ? Qt.PointingHandCursor : Qt.ArrowCursor } }
                }
            }
        }
        Area { id: editor; objectName: "editor"; visible: v.editing; x: 48; width: split.half - 72; height: parent.height - 24 }
        // Transcript, Ask, People --------------------------------------------
        Rectangle {
            visible: v.aside
            x: split.half; width: 1; height: parent.height; color: grip.containsMouse || grip.pressed ? Theme.lamp : Theme.rule
            MouseArea { id: grip; z: 9; anchors { fill: parent; leftMargin: -5; rightMargin: -5 } hoverEnabled: true; cursorShape: Qt.SplitHCursor
                onPositionChanged: e => { if (pressed) v.cut = Math.max(0.36, Math.min(0.7, mapToItem(split, e.x, 0).x / split.width)) } }
        }
        Item {
            visible: v.aside
            x: split.half + 1; width: parent.width - x; height: parent.height
            Tabs { id: tabs; x: 24; names: [hush.t.transcript, hush.t.ask, hush.t.people]; current: v.panel; onPicked: i => v.panel = i }
            Btn { id: finder; visible: v.panel === 0 && !v.finding && lines.count > 0; anchors { right: parent.right; rightMargin: 14; verticalCenter: tabs.verticalCenter } icon_: "search"; tip: hush.t.find_here + "  Ctrl F"; onClicked: v.find() }
            Row {
                id: findRow
                visible: v.finding && v.panel === 0
                anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: 46; leftMargin: 24; rightMargin: 14 }
                spacing: 2
                Field { id: seek_; icon_: "search"; width: parent.width - 180; placeholderText: hush.t.find_here
                    Keys.onReturnPressed: e => v.step(e.modifiers & Qt.ShiftModifier ? -1 : 1)
                    Keys.onEnterPressed: v.step(1)
                    Keys.onUpPressed: v.step(-1)
                    Keys.onDownPressed: v.step(1)
                    Keys.onEscapePressed: { v.finding = false; v.forceActiveFocus() } }
                Label { width: 66; horizontalAlignment: Text.AlignHCenter; anchors.verticalCenter: parent.verticalCenter; color: Theme.soft; text: !v.needle ? "" : v.hits.length ? (v.hit + 1) + " / " + v.hits.length : hush.t.find_none }
                Btn { icon_: "chevron"; rotation: 180; enabled: v.hits.length > 1; Accessible.name: hush.t.find_before; onClicked: v.step(-1); anchors.verticalCenter: parent.verticalCenter }
                Btn { icon_: "chevron"; enabled: v.hits.length > 1; Accessible.name: hush.t.find_after; onClicked: v.step(1); anchors.verticalCenter: parent.verticalCenter }
                Btn { icon_: "close"; tip: hush.t.close; onClicked: v.finding = false; anchors.verticalCenter: parent.verticalCenter }
            }
            ListView {
                acceptedButtons: Qt.NoButton
                id: lines
                visible: v.panel === 0
                anchors { fill: parent; topMargin: findRow.visible ? 92 : 44; leftMargin: 12; rightMargin: 12 }
                property string of: ""
                // New lines, same place: correcting a word two hours in must not jump back to the start.
                function load() {
                    const now = hush.meeting.id || "", top = of === now ? indexAt(20, contentY + 4) : -1, off = top >= 0 && itemAtIndex(top) ? contentY - itemAtIndex(top).y : 0
                    model = v.segs; of = now
                    if (top > 0 && top < count) { positionViewAtIndex(top, ListView.Beginning); contentY += off }
                }
                Component.onCompleted: load()
                Connections { target: v; function onSegsChanged() { lines.load() } }
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                bottomMargin: 20
                T.ScrollBar.vertical: Bar {}
                delegate: Rectangle {
                    id: line
                    width: ListView.view.width - 10
                    height: words2.y + words2.implicitHeight + 9
                    radius: 10
                    opacity: !v.only || modelData.speaker === v.only ? 1 : 0.28
                    readonly property bool opens: index === 0 || (lines.model[index - 1] || {}).speaker !== modelData.speaker
                    color: v.spokenLine === index && (v.playing || !v.needle) || v.needle && v.hits[v.hit] === index ? Theme.glow : over.hovered ? Qt.alpha(Theme.ink, 0.04) : "transparent"
                    Label { id: name; visible: line.opens && !!modelData.speaker; x: 12; y: 9; text: modelData.speaker; color: Theme.voice(modelData.voice); font.weight: Font.DemiBold; font.pixelSize: Theme.px(13)
                        HoverHandler { cursorShape: Qt.PointingHandCursor }
                        TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: { rename.segment = modelData.id; rename.old = modelData.speaker; newName.text = modelData.speaker; rename.open() } } }
                    Label { x: 12; y: words2.y + 2; text: modelData.clock; color: Theme.soft; font.pixelSize: Theme.px(12) }
                    Label { id: words2; x: 58; y: name.visible ? 28 : 7; width: parent.width - x - 14; textFormat: v.needle ? Text.RichText : Text.PlainText; text: v.needle ? v.lit(modelData.text) : modelData.text; wrapMode: Text.Wrap; font.pixelSize: Theme.reading; lineHeight: 1.35 }
                    HoverHandler { id: over }
                    TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: { v.seek(modelData.start); if (v.m.has_audio) v.play() } }
                    Rectangle {
                        visible: over.hovered && !v.m.binned; anchors { right: parent.right; rightMargin: 4; top: parent.top; topMargin: 2 } width: 94; height: 30; radius: 15; color: Theme.lift; border.color: Theme.rule
                        Row { anchors.centerIn: parent
                            Btn { implicitHeight: 28; implicitWidth: 30; icon_: "people"; tip: hush.t.who_spoke; onClicked: { rename.segment = modelData.id; rename.old = modelData.speaker; newName.text = modelData.speaker; rename.open(); rename.one = !line.opens || !modelData.speaker } }
                            Btn { implicitHeight: 28; implicitWidth: 30; icon_: "edit"; tip: hush.t.edit_line; onClicked: { fix.segment = modelData.id; fixText.text = modelData.raw; fix.open() } }
                            Btn { implicitHeight: 28; implicitWidth: 30; icon_: "hush"; tip: hush.t.hush_line; onClicked: { erase.a = modelData.start; erase.b = modelData.end; erase.open() } } }
                    }
                }
                Label { visible: !lines.count; x: 12; y: 10; text: v.m.busy && !v.m.recording && !v.writing ? (hush.t.s_transcribing + "…") : hush.t.empty_transcript_view; color: Theme.soft }
            }
            Chat { visible: v.panel === 1; anchors { fill: parent; topMargin: 40 } side: 24 }
            Column {
                visible: v.panel === 2
                anchors { fill: parent; topMargin: 56; leftMargin: 24; rightMargin: 24 }
                spacing: 12
                Repeater {
                    model: v.shares
                    Item {
                        width: parent.width; height: 44
                        Label { text: modelData.name; font.pixelSize: Theme.reading; font.weight: Font.DemiBold; width: parent.width - 60 }
                        Label { anchors.right: parent.right; text: Math.round(modelData.part * 100) + "%"; color: Theme.soft }
                        Rectangle { y: 27; width: parent.width; height: 4; radius: 2; color: Theme.rule; Rectangle { width: parent.width * modelData.part; height: 4; radius: 2; color: Theme.voice(modelData.voice) } }
                        TapHandler { gesturePolicy: TapHandler.ReleaseWithinBounds; onTapped: { rename.segment = -1; rename.old = modelData.name; newName.text = modelData.name; rename.open() } }
                        HoverHandler { cursorShape: Qt.PointingHandCursor }
                    }
                }
                Repeater { model: (v.m.people || []).filter(p => (v.m.speakers || []).indexOf(p) < 0); Label { text: modelData; font.pixelSize: Theme.reading } }
                Label { text: hush.t.people_hint; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; lineHeight: 1.35 }
                Btn { text: hush.pairing.uid === v.m.id ? hush.t.disconnect : hush.t.connect_tab; icon_: "link"; kind: "soft"; onClicked: hush.pairing.uid === v.m.id ? hush.unpair() : pair.open() }
                PairCode { visible: hush.pairing.uid === v.m.id && !!v.m.id; width: parent.width }
            }
        }
    }
    FileDialog {
        id: save
        fileMode: FileDialog.SaveFile
        nameFilters: ["Word (*.docx)", "PDF (*.pdf)", "Markdown (*.md)", "HTML (*.html)", "SRT (*.srt)"]
        onAccepted: hush.exportTo(selectedFile)
    }
    Dialogue { id: remove; title: hush.t.delete_title; body: hush.t.delete_body; confirm: hush.t.erase_now; danger: true; onConfirmed: { v.stop(); v.each(p => p.source = ""); hush.erase(v.m.id) } }
    Dialogue { id: erase; property real a; property real b; title: hush.t.hush_title; body: hush.t.hush_body; confirm: hush.t.hush_verb; danger: true
        onConfirmed: { v.stop(); v.each(p => p.source = ""); hush.hushPart(a, b) } }
    Dialogue {
        id: rename; property string old; property int segment: -1; property bool one: false
        title: segment >= 0 ? hush.t.who_spoke : hush.t.rename_speaker; confirm: hush.t.rename; canConfirm: newName.text.trim() !== ""
        readonly property bool known: hush.voices.indexOf(newName.text.trim()) >= 0
        onAboutToShow: one = false
        onOpened: { newName.forceActiveFocus(); newName.selectAll(); keep.checked = false }
        onConfirmed: { if (one || !old) hush.setSpeaker(segment, newName.text); else hush.renameSpeaker(old, newName.text); if (keep.checked && keepRow.visible) hush.rememberVoice(newName.text.trim()) }
        Field { id: newName; width: parent.width; onAccepted: { rename.confirmed(); rename.close() } }
        Flow { width: parent.width; spacing: 6; Repeater { model: (v.m.speakers || []).concat((v.m.people || []).filter(p => (v.m.speakers || []).indexOf(p) < 0)).filter(p => p !== rename.old); Btn { text: modelData; kind: "soft"; onClicked: newName.text = modelData } } }
        Seg { visible: rename.segment >= 0 && !!rename.old; options: [{ id: "", name: hush.t.every_line }, { id: "1", name: hush.t.this_line }]; value: rename.one ? "1" : ""; onPicked: id => rename.one = id === "1" }
        SetRow { id: keepRow; visible: !!v.m.has_audio && !rename.one && !rename.known; text: hush.t.remember_voice; note: hush.t.remember_hint; Toggle { id: keep; Accessible.name: hush.t.remember_voice } }
    }
    Dialogue {
        id: word
        title: hush.t.fix_word; body: hush.t.fix_word_body; confirm: hush.t.replace; canConfirm: wrong.text.trim() !== "" && right.text.trim() !== ""
        onOpened: { wrong.text = ""; right.text = ""; wrong.forceActiveFocus() }
        onConfirmed: hush.replaceWord(wrong.text, right.text, learn.checked)
        Field { id: wrong; width: parent.width; placeholderText: hush.t.heard_as; onAccepted: right.forceActiveFocus() }
        Field { id: right; width: parent.width; placeholderText: hush.t.should_be; onAccepted: if (word.canConfirm) { word.confirmed(); word.close() } }
        SetRow { text: hush.t.learn_word; Toggle { id: learn; checked: true; Accessible.name: hush.t.learn_word } }
    }
    Dialogue {
        id: folder
        title: hush.t.move_to; onConfirmed: hush.move(v.m.id, folderName.text)
        onOpened: { folderName.text = v.m.folder || ""; folderName.forceActiveFocus() }
        Field { id: folderName; width: parent.width; placeholderText: hush.t.folder_name; onAccepted: { folder.confirmed(); folder.close() } }
        Flow { width: parent.width; spacing: 6; Repeater { model: hush.folders; Btn { text: modelData; kind: "soft"; onClicked: folderName.text = modelData } } Btn { text: hush.t.no_folder; onClicked: folderName.text = "" } }
    }
    Dialogue {
        id: fix; property int segment
        title: hush.t.edit_line; canConfirm: fixText.text.trim() !== ""
        onOpened: fixText.edit.forceActiveFocus()
        onConfirmed: hush.editSegment(segment, fixText.text)
        Rectangle { width: parent.width; height: 130; radius: 10; color: Theme.lift; border.color: Theme.rule; Area { id: fixText; anchors { fill: parent; margins: 12 } } }
    }
    Dialogue {
        id: again
        property string model; property string language; property string people: "0"
        title: hush.t.again_title; body: hush.t.again_body; confirm: hush.t.transcribe
        onOpened: { const used = hush.models.filter(m => m.kind === "speech" && m.used); model = used.length ? used[0].id : ""; language = hush.settings.language; people = "0" }
        onConfirmed: hush.transcribeWith(v.m.id, model, language, parseInt(people))
        SetRow { text: hush.t.speech_model; Pick { value: again.model; options: hush.models.filter(m => m.kind === "speech" && m.installed).map(m => ({ id: m.id, name: m.name })); onPicked: id => again.model = id } }
        SetRow { text: hush.t.spoken_language; Pick { value: again.language; options: hush.languages; onPicked: id => again.language = id } }
        SetRow { text: hush.t.people_count; Pick { value: again.people; options: [{ id: "0", name: hush.t.auto_detect }].concat([1, 2, 3, 4, 5, 6, 7, 8].map(n => ({ id: String(n), name: String(n) }))); onPicked: id => again.people = id } }
    }
    Dialogue {
        id: jot
        title: hush.t.my_notes; body: hush.t.own_hint
        onOpened: { jotText.text = v.m.jottings || ""; jotText.edit.cursorPosition = jotText.text.length; jotText.edit.forceActiveFocus() }
        onConfirmed: hush.setJottings(v.m.id, jotText.text)
        Rectangle { width: parent.width; height: 180; radius: 10; color: Theme.lift; border.color: Theme.rule; Area { id: jotText; anchors { fill: parent; margins: 12 } } }
    }
    Dialogue {
        id: when
        title: hush.t.change_date; body: hush.t.date_hint; canConfirm: /^\d{4}-\d\d-\d\d \d\d:\d\d$/.test(whenText.text.trim())
        onOpened: { whenText.text = v.m.created || ""; whenText.forceActiveFocus() }
        onConfirmed: hush.setDate(v.m.id, whenText.text)
        Field { id: whenText; width: parent.width; placeholderText: "2026-12-24 14:30"; onAccepted: if (when.canConfirm) { when.confirmed(); when.close() } }
    }
    Dialogue {
        id: pair
        title: hush.t.connect_tab; confirm: hush.t.connect_tab; onConfirmed: hush.pair(v.m.id, link.text); onOpened: link.forceActiveFocus()
        Field { id: link; width: parent.width; placeholderText: hush.t.meeting_link; onAccepted: { pair.confirmed(); pair.close() } }
    }
}
