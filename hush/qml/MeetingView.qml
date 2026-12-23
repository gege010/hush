import QtQuick
import QtQuick.Dialogs
import QtQuick.Templates as T
import QtMultimedia

Item {
    id: v
    readonly property var m: hush.meeting
    readonly property bool working: hush.work.uid === m.id && hush.work.kind !== ""
    readonly property bool writing: working && hush.work.kind === "writing"
    property bool editing: false
    property int panel: 0
    property real position: 0
    property bool playing: false
    property real speed: 1
    property string openId: ""
    signal gone()
    onMChanged: if (m.id !== openId) { openId = m.id || ""; stop(); position = 0; editing = false; title.text = m.raw_title || ""; if (!m.id) gone() } else if (!title.activeFocus) title.text = m.raw_title || ""
    onPanelChanged: if (panel === 1) hush.setScope("")

    // Both tracks play together, so nothing has to be mixed to disk.
    Instantiator { id: players; model: v.m.audio || []; delegate: MediaPlayer { source: modelData; audioOutput: AudioOutput {} playbackRate: v.speed } }
    function each(f) { for (let i = 0; i < players.count; i++) if (players.objectAt(i)) f(players.objectAt(i)) }
    function play() { if (!players.count) return; if (position >= m.duration - 0.2) position = 0; each(p => { p.position = position * 1000; p.play() }); playing = true }
    function pause() { each(p => p.pause()); playing = false }
    function stop() { each(p => p.stop()); playing = false }
    function seek(s) { position = s; each(p => p.position = s * 1000); const i = lineAt(s); if (i >= 0) lines.positionViewAtIndex(i, ListView.Center) }
    function lineAt(s) { const g = m.segments || []; let found = -1; for (let i = 0; i < g.length && g[i].start <= s + 0.3; i++) found = i; return found }
    readonly property int spokenLine: position > 0 || playing ? lineAt(position) : -1
    Timer { interval: 60; repeat: true; running: v.playing; onTriggered: { const p = players.objectAt(0); if (!p) return v.playing = false; v.position = Math.min(v.m.duration, p.position / 1000); if (p.playbackState === MediaPlayer.StoppedState) v.playing = false } }
    onSpokenLineChanged: if (playing && spokenLine >= 0 && !lines.moving) lines.positionViewAtIndex(spokenLine, ListView.Contain)
    Connections { target: hush; function onSeek(s) { v.panel = 0; Qt.callLater(() => { v.seek(s); v.play() }) } }

    TextInput {
        id: title
        x: 48; y: 30; width: parent.width - 330; clip: true
        color: Theme.ink; selectionColor: Theme.glow; selectedTextColor: Theme.ink; selectByMouse: true
        font { family: Theme.family; pixelSize: 28; weight: Font.Medium; letterSpacing: -0.5 }
        Accessible.name: hush.t.rename
        onEditingFinished: hush.setTitle(v.m.id, text)
    }
    Row {
        x: 48; y: 70; spacing: 16
        Label { text: (v.m.day || "") + "  " + (v.m.time || ""); color: Theme.soft }
        Label { visible: !!text; text: v.m.length || ""; color: Theme.soft }
        Label { visible: !!text; text: v.m.platform || ""; color: Theme.soft }
        Label { visible: !!text; text: v.m.folder || ""; color: Theme.lamp }
    }
    Row {
        anchors { right: parent.right; rightMargin: 34; top: parent.top; topMargin: 32 }
        spacing: 2
        Btn { visible: v.editing; text: hush.t.done; kind: "filled"; onClicked: { hush.setNotes(v.m.id, editor.text); v.editing = false } }
        Btn { visible: !v.editing && !!v.m.notes && !v.writing; icon_: "copy"; tip: hush.t.copy; onClicked: hush.copy(v.m.notes) }
        Btn { visible: !v.editing && !v.writing; icon_: "edit"; tip: hush.t.edit; onClicked: { editor.text = v.m.notes; v.editing = true; editor.edit.forceActiveFocus() } }
        Btn { icon_: "export"; tip: hush.t.export; onClicked: save.open() }
        Btn { id: more; icon_: "more"; tip: hush.t.more; onClicked: menu.opened ? menu.close() : menu.open()
            Sheet {
                id: menu
                x: more.width - width; y: more.height + 6; width: 250
                contentItem: Column {
                    MenuRow { width: 238; icon_: "edit"; text: v.m.notes ? hush.t.rewrite_notes : hush.t.write_notes; enabled: !v.m.busy; onClicked: { menu.close(); hush.writeNotes(v.m.id) } }
                    MenuRow { width: 238; visible: !!v.m.has_audio; icon_: "mic"; text: v.m.segments && v.m.segments.length ? hush.t.transcribe_again : hush.t.transcribe; enabled: !v.m.busy; onClicked: { menu.close(); hush.transcribe(v.m.id) } }
                    MenuRow { width: 238; icon_: "folder"; text: hush.t.move_to; onClicked: { menu.close(); folder.open() } }
                    MenuRow { width: 238; visible: !!v.m.has_audio; icon_: "file"; text: hush.t.show_files; onClicked: { menu.close(); hush.showFiles(v.m.id) } }
                    MenuRow { width: 238; icon_: "trash"; danger: true; text: hush.t.delete; enabled: !v.m.busy; onClicked: { menu.close(); remove.open() } }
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
        TimeLine { anchors { left: playBtn.right; right: rate.left; leftMargin: 16; rightMargin: 14; verticalCenter: parent.verticalCenter } peaks: v.m.peaks || []; segments: v.m.segments || []; quiet: v.m.quiet || []; duration: v.m.duration || 0; position: v.position; onSought: s => v.seek(s) }
        Btn { id: rate; width: 52; anchors { right: parent.right; verticalCenter: parent.verticalCenter } text: v.speed + "×"; onClicked: v.speed = v.speed === 1 ? 1.5 : v.speed === 1.5 ? 2 : 1 }
    }
    Item {
        id: split
        anchors { fill: parent; topMargin: strip.visible ? 182 : 112 }
        readonly property int half: Math.round(width * 0.57)
        // Notes -----------------------------------------------------------
        Flickable {
            id: page
            visible: !v.editing
            x: 48; width: split.half - 72; height: parent.height
            contentHeight: body.height + 40; clip: true
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: Bar {}
            Column {
                id: body
                width: page.width - 16
                spacing: 0
                Rectangle {
                    visible: !!v.m.stale && !v.working
                    width: parent.width; height: visible ? staleText.implicitHeight + 28 : 0; radius: 12; color: Theme.glow
                    Label { id: staleText; x: 16; y: 14; width: parent.width - 160; wrapMode: Text.Wrap; text: hush.t.stale; lineHeight: 1.25 }
                    Btn { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } text: hush.t.rewrite_notes; kind: "filled"; onClicked: hush.writeNotes(v.m.id) }
                }
                Column {
                    visible: !!v.m.busy
                    width: parent.width; spacing: 12; bottomPadding: 18
                    Row {
                        spacing: 12
                        Label { text: v.working ? hush.work.label : hush.t.s_waiting; font.pixelSize: 17; font.weight: Font.DemiBold; color: Theme.lamp; anchors.verticalCenter: parent.verticalCenter }
                        Label { visible: v.working && hush.work.progress > 0.01; text: Math.round(hush.work.progress * 100) + "%"; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
                        Btn { visible: v.working; text: hush.t.stop; onClicked: hush.stopWork() }
                    }
                    Rectangle { visible: v.working && hush.work.progress > 0; width: parent.width; height: 2; radius: 1; color: Theme.rule; Rectangle { width: parent.width * hush.work.progress; height: 2; radius: 1; color: Theme.lamp; Behavior on width { NumberAnimation { duration: Theme.still ? 0 : 300 } } } }
                    Label { visible: v.writing; width: parent.width; wrapMode: Text.Wrap; textFormat: Text.MarkdownText; text: v.writing ? hush.work.preview : ""; font.pixelSize: Theme.reading; lineHeight: 1.4 }
                }
                Column {
                    visible: !v.m.notes && !v.m.busy
                    width: parent.width; spacing: 10; topPadding: 8
                    Label { text: hush.t.empty_notes; font.pixelSize: 17; font.weight: Font.DemiBold }
                    Label { width: Math.min(420, parent.width); text: hush.t.empty_notes_body; wrapMode: Text.Wrap; color: Theme.soft; lineHeight: 1.35 }
                    Row {
                        topPadding: 8; spacing: 6
                        Btn { visible: !!v.m.segments && v.m.segments.length > 0; text: hush.t.write_notes; kind: "filled"; onClicked: hush.writeNotes(v.m.id) }
                        Btn { visible: !!v.m.has_audio && (!v.m.segments || !v.m.segments.length); text: hush.t.transcribe; kind: "filled"; onClicked: hush.transcribe(v.m.id) }
                        Pick { bare: true; options: hush.templates; value: hush.settings.template; onPicked: id => { hush.set("template", id); if (id === "custom") style.open() } }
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
                            font.pixelSize: block.head ? 18 : index === 0 && modelData.kind === "p" ? 17 : Theme.reading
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
                    Label { text: hush.t.my_notes; font.pixelSize: 18; font.weight: Font.DemiBold }
                    Label { text: v.m.jottings || ""; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.reading; lineHeight: 1.4; color: Theme.soft }
                }
            }
        }
        Area { id: editor; visible: v.editing; x: 48; width: split.half - 72; height: parent.height - 24 }
        // Transcript, Ask, People --------------------------------------------
        Rectangle { x: split.half; width: 1; height: parent.height; color: Theme.rule }
        Item {
            x: split.half + 1; width: parent.width - x; height: parent.height
            Tabs { id: tabs; x: 24; names: [hush.t.transcript, hush.t.ask, hush.t.people]; current: v.panel; onPicked: i => v.panel = i }
            ListView {
                id: lines
                visible: v.panel === 0
                anchors { fill: parent; topMargin: 44; leftMargin: 12; rightMargin: 12 }
                model: v.m.segments || []
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                bottomMargin: 20
                T.ScrollBar.vertical: Bar {}
                delegate: Rectangle {
                    id: line
                    width: ListView.view.width - 10
                    height: words2.y + words2.implicitHeight + 9
                    radius: 10
                    readonly property bool opens: index === 0 || v.m.segments[index - 1].speaker !== modelData.speaker
                    color: v.spokenLine === index ? Theme.glow : over.hovered ? Qt.alpha(Theme.ink, 0.04) : "transparent"
                    Label { id: name; visible: line.opens && !!modelData.speaker; x: 12; y: 9; text: modelData.speaker; color: Theme.voice(modelData.voice); font.weight: Font.DemiBold; font.pixelSize: 13
                        HoverHandler { cursorShape: Qt.PointingHandCursor }
                        TapHandler { onTapped: { rename.old = modelData.speaker; newName.text = modelData.speaker; rename.open() } } }
                    Label { x: 12; y: words2.y + 2; text: modelData.clock; color: Theme.soft; font.pixelSize: 12 }
                    Label { id: words2; x: 58; y: name.visible ? 28 : 7; width: parent.width - x - 34; text: modelData.text; wrapMode: Text.Wrap; font.pixelSize: Theme.reading; lineHeight: 1.35 }
                    HoverHandler { id: over }
                    TapHandler { onTapped: { v.seek(modelData.start); if (v.m.has_audio) v.play() } }
                    Btn { visible: over.hovered || hovered || visualFocus; anchors { right: parent.right; rightMargin: 4; top: parent.top; topMargin: words2.y - 3 } implicitHeight: 28; implicitWidth: 28; icon_: "hush"; tip: hush.t.hush_line; onClicked: { erase.a = modelData.start; erase.b = modelData.end; erase.open() } }
                }
                Label { visible: !lines.count; x: 12; y: 10; text: v.m.busy ? (hush.t.s_transcribing + "…") : hush.t.empty_transcript_view; color: Theme.soft }
            }
            Chat { visible: v.panel === 1; anchors { fill: parent; topMargin: 40 } side: 24 }
            Column {
                visible: v.panel === 2
                anchors { fill: parent; topMargin: 56; leftMargin: 24; rightMargin: 24 }
                spacing: 12
                Repeater { model: v.m.people || []; Label { text: modelData; font.pixelSize: Theme.reading } }
                Label { text: hush.t.people_hint; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; lineHeight: 1.35 }
                Btn { text: hush.pairing.uid === v.m.id ? hush.t.disconnect : hush.t.connect_tab; icon_: "link"; kind: "soft"; onClicked: hush.pairing.uid === v.m.id ? hush.unpair() : pair.open() }
                PairCode { visible: hush.pairing.uid === v.m.id && !!v.m.id; width: parent.width }
            }
        }
    }
    FileDialog {
        id: save
        fileMode: FileDialog.SaveFile
        nameFilters: ["Word (*.docx)", "PDF (*.pdf)", "Markdown (*.md)", "SRT (*.srt)"]
        onAccepted: hush.exportTo(selectedFile)
    }
    Dialogue { id: remove; title: hush.t.delete_title; body: hush.t.delete_body; confirm: hush.t.delete; danger: true; onConfirmed: { v.stop(); hush.remove(v.m.id) } }
    Dialogue { id: erase; property real a; property real b; title: hush.t.hush_title; body: hush.t.hush_body; confirm: hush.t.hush_verb; danger: true
        onConfirmed: { v.stop(); v.each(p => p.source = ""); hush.hushPart(a, b) } }
    Dialogue {
        id: rename; property string old
        title: hush.t.rename_speaker; confirm: hush.t.rename; canConfirm: newName.text.trim() !== ""
        onOpened: { newName.forceActiveFocus(); newName.selectAll() }
        onConfirmed: hush.renameSpeaker(old, newName.text)
        Field { id: newName; width: parent.width; onAccepted: { rename.confirmed(); rename.close() } }
        Flow { width: parent.width; spacing: 6; Repeater { model: v.m.people || []; Btn { text: modelData; kind: "soft"; onClicked: newName.text = modelData } } }
    }
    Dialogue {
        id: folder
        title: hush.t.move_to; onConfirmed: hush.move(v.m.id, folderName.text)
        onOpened: { folderName.text = v.m.folder; folderName.forceActiveFocus() }
        Field { id: folderName; width: parent.width; placeholderText: hush.t.folder_name; onAccepted: { folder.confirmed(); folder.close() } }
        Flow { width: parent.width; spacing: 6; Repeater { model: hush.folders; Btn { text: modelData; kind: "soft"; onClicked: folderName.text = modelData } } Btn { text: hush.t.no_folder; onClicked: folderName.text = "" } }
    }
    Dialogue {
        id: style
        title: hush.t.custom_style; onConfirmed: hush.set("custom_style", styleText.text); onOpened: { styleText.text = hush.settings.custom_style; styleText.forceActiveFocus() }
        Field { id: styleText; width: parent.width }
    }
    Dialogue {
        id: pair
        title: hush.t.connect_tab; confirm: hush.t.connect_tab; onConfirmed: hush.pair(v.m.id, link.text); onOpened: link.forceActiveFocus()
        Field { id: link; width: parent.width; placeholderText: hush.t.meeting_link; onAccepted: { pair.confirmed(); pair.close() } }
    }
}
