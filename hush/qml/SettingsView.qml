import QtQuick
import QtQuick.Dialogs
import QtQuick.Templates as T

Item {
    id: v
    property int tab: 0
    property var ledger: []
    readonly property var s: hush.settings
    property int was: 0
    onTabChanged: { if (tab === 4) ledger = hush.ledger(); scroll.contentY = 0; shift.from = tab > was ? 14 : -14; was = tab; if (!Theme.still) turn.restart() }
    ParallelAnimation { id: turn; NumberAnimation { id: shift; target: slide; property: "x"; to: 0; duration: Theme.glide; easing.type: Easing.OutCubic } NumberAnimation { target: pages; property: "opacity"; from: 0.3; to: 1; duration: Theme.quick } }
    Label { x: 48; y: 34; text: hush.t.settings; font.pixelSize: Theme.heading; font.weight: Font.Medium; font.letterSpacing: -0.5 }
    Tabs { x: 48; y: 88; names: [hush.t.look, hush.t.general, hush.t.recording_tab, hush.t.models, hush.t.privacy, hush.t.connections]; current: v.tab; onPicked: i => v.tab = i }
    Flickable {
        id: scroll
        acceptedButtons: Qt.NoButton
        anchors { fill: parent; topMargin: 134 }
        contentHeight: pages.height + 40; clip: true
        boundsBehavior: Flickable.StopAtBounds
        T.ScrollBar.vertical: Bar {}
        Item {
            id: pages
            transform: Translate { id: slide }
            x: 48; width: Math.min(760, parent.width - 96); height: children[v.tab].height
            LookView { visible: v.tab === 0; width: parent.width }
            Column {
                visible: v.tab === 1; width: parent.width
                SetRow { text: hush.t.ui_language; Pick { value: v.s.ui_language; options: [{ id: "", name: hush.t.system }, { id: "id", name: "Bahasa Indonesia" }, { id: "en", name: "English" }]; onPicked: id => hush.set("ui_language", id) } }
                SetRow { text: hush.t.your_name; Field { text: v.s.name; placeholderText: hush.t.me; onEditingFinished: hush.set("name", text.trim()) } }
                SetRow { text: hush.t.auto_notes; Toggle { checked: v.s.auto_notes; onToggled: hush.set("auto_notes", checked); Accessible.name: hush.t.auto_notes } }
                SetRow { text: hush.t.language; Pick { value: v.s.notes_language; options: [{ id: "auto", name: hush.t.auto }, { id: "id", name: "Bahasa Indonesia" }, { id: "en", name: "English" }]; onPicked: id => hush.set("notes_language", id) } }
                SetRow {
                    id: styles
                    readonly property var now: hush.templates.find(t => t.id === v.s.template) || hush.templates[0]
                    text: hush.t.template
                    Row {
                        spacing: 4
                        Btn { visible: styles.now.own; icon_: "trash"; tip: hush.t.remove; onClicked: hush.removeTemplate(styles.now.id); anchors.verticalCenter: parent.verticalCenter }
                        Btn { visible: styles.now.own; icon_: "edit"; tip: hush.t.edit; onClicked: { style.key = styles.now.id; styleName.text = styles.now.name; styleText.text = styles.now.text; style.open() } anchors.verticalCenter: parent.verticalCenter }
                        Btn { icon_: "plus"; tip: hush.t.new_style; onClicked: { style.key = ""; styleName.text = ""; styleText.text = ""; style.open() } anchors.verticalCenter: parent.verticalCenter }
                        Pick { value: v.s.template; options: hush.templates; onPicked: id => hush.set("template", id) }
                    }
                }
                SetRow { text: hush.t.background; note: hush.t.background_hint; Toggle { checked: v.s.background; onToggled: hush.set("background", checked); Accessible.name: hush.t.background } }
                SetRow { visible: v.s.can_autostart; text: hush.t.autostart; Toggle { checked: v.s.autostart; onToggled: hush.setAutostart(checked); Accessible.name: hush.t.autostart } }
                SetRow { text: hush.t.updates; Toggle { checked: v.s.updates; onToggled: hush.set("updates", checked); Accessible.name: hush.t.updates } }
                SetRow {
                    text: hush.t.version.replace("{0}", appVersion)
                    Row { spacing: 4
                        Btn { text: hush.t.licences; onClicked: hush.showLicences(); anchors.verticalCenter: parent.verticalCenter }
                        Btn { visible: hush.update.state === ""; text: hush.t.check_update; kind: "soft"; onClicked: hush.checkUpdate(); anchors.verticalCenter: parent.verticalCenter }
                        Btn { visible: hush.update.state !== ""; enabled: hush.update.state === "found"; text: hush.update.state === "loading" ? hush.t.update_loading.replace("{0}", Math.round(hush.update.progress * 100)) : hush.t.update_now + " " + hush.update.version; kind: "filled"; onClicked: hush.installUpdate(); anchors.verticalCenter: parent.verticalCenter }
                    }
                }
                SetRow { text: hush.t.log; note: hush.t.log_hint; Btn { text: hush.t.show; kind: "soft"; onClicked: hush.showLog() } }
            }
            Column {
                visible: v.tab === 2; width: parent.width
                SetRow { text: hush.t.spoken_language; Pick { value: v.s.language; options: hush.languages; onPicked: id => hush.set("language", id) } }
                SetRow { text: hush.t.vocabulary; note: hush.t.vocabulary_hint; Field { width: 300; text: v.s.vocabulary; onEditingFinished: hush.set("vocabulary", text) } }
                SetRow { text: hush.t.live_transcript; Toggle { checked: v.s.live; onToggled: hush.set("live", checked); Accessible.name: hush.t.live_transcript } }
                SetRow { text: hush.t.fluent; note: hush.t.fluent_hint; Toggle { checked: v.s.fluent; onToggled: hush.set("fluent", checked); Accessible.name: hush.t.fluent } }
                SetRow { text: hush.t.diarize; Toggle { checked: v.s.diarize; onToggled: hush.set("diarize", checked); Accessible.name: hush.t.diarize } }
                SetRow { text: hush.t.voices_known; note: hush.voices.length ? "" : hush.t.voices_none
                    Flow { width: hush.voices.length ? 380 : 0; spacing: 6; layoutDirection: Qt.RightToLeft
                        Repeater { model: hush.voices; Btn { text: modelData; kind: "soft"; icon_: "trash"; tip: hush.t.remove; onClicked: hush.forgetVoice(modelData) } } } }
                SetRow { text: hush.t.keep_audio; note: hush.t.keep_hint
                    Pick { value: v.s.keep_audio ? v.s.audio_days : "never"
                        options: [{ id: "", name: hush.t.keep_forever }].concat(["90", "30", "7"].map(n => ({ id: n, name: hush.t.keep_days.replace("{0}", n) })), [{ id: "never", name: hush.t.keep_never }])
                        onPicked: id => { hush.set("keep_audio", id !== "never"); hush.set("audio_days", id === "never" ? "" : id) } } }
                SetRow { visible: v.s.can_detect; text: hush.t.detect; Toggle { checked: v.s.detect; onToggled: hush.set("detect", checked); Accessible.name: hush.t.detect } }
                SetRow { visible: v.s.can_detect && v.s.detect; text: hush.t.auto_record; note: hush.t.auto_record_hint; Toggle { checked: v.s.auto_record; onToggled: hush.set("auto_record", checked); Accessible.name: hush.t.auto_record } }
                SetRow { visible: v.s.can_detect; text: hush.t.auto_stop; Toggle { checked: v.s.auto_stop; enabled: v.s.detect; onToggled: hush.set("auto_stop", checked); Accessible.name: hush.t.auto_stop } }
                SetRow { visible: v.s.can_dictate; text: hush.t.shortcuts; note: hush.shortcutList.map((s, i) => (i ? s.text : hush.t.start_finish) + ": " + s.keys + (s.taken ? " (" + hush.t.shortcut_taken + ")" : "")).join("\n"); Toggle { checked: v.s.shortcuts; onToggled: hush.set("shortcuts", checked); Accessible.name: hush.t.shortcuts } }
                SetRow { visible: v.s.can_dictate; text: hush.t.dictation; note: hush.t.dictation_hint.replace("{0}", v.s.hotkey); Toggle { checked: v.s.dictation; onToggled: hush.set("dictation", checked); Accessible.name: hush.t.dictation } }
            }
            Column {
                visible: v.tab === 3; width: parent.width
                Label { text: hush.t.notes_model; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; topPadding: 6; bottomPadding: 4 }
                Repeater { model: hush.models.filter(m => m.kind === "notes"); ModelRow { m: modelData } }
                Label { text: hush.t.speech_model; font.pixelSize: Theme.px(17); font.weight: Font.DemiBold; topPadding: 28; bottomPadding: 4 }
                Repeater { model: hush.models.filter(m => m.kind === "speech"); ModelRow { m: modelData } }
                Item { width: 1; height: 24 }
                Repeater { model: hush.models.filter(m => m.kind === "voices" || m.kind === "engine"); ModelRow { m: modelData } }
            }
            Column {
                visible: v.tab === 4; width: parent.width; spacing: 10
                Column {
                    width: parent.width
                    SetRow { visible: v.s.can_hide; text: hush.t.private_screen; note: hush.t.private_screen_hint; Toggle { checked: v.s.private_screen; onToggled: hush.set("private_screen", checked); Accessible.name: hush.t.private_screen } }
                    SetRow {
                        id: vault
                        readonly property bool busy: hush.work.kind === "saving" || hush.work.kind === "restoring"
                        text: hush.t.backup; note: hush.t.backup_hint
                        Row { spacing: 4
                            Btn { text: hush.t.open_library; onClicked: hush.showFiles("") }
                            Btn { visible: !vault.busy; text: hush.t.restore; onClicked: bring.open() }
                            Btn { visible: !vault.busy; text: hush.t.backup_make; kind: "soft"; onClicked: put.open() }
                            Btn { visible: vault.busy; enabled: hush.work.kind === "saving"; text: hush.work.label + "  " + Math.round(hush.work.progress * 100) + "%"; kind: "soft"; tip: hush.t.stop; onClicked: hush.stopWork() } }
                    }
                }
                Label { text: hush.t.privacy_title; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: Theme.px(22); font.weight: Font.Medium; topPadding: 6 }
                Label { text: v.ledger.length ? hush.t.privacy_body : hush.t.ledger_empty; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.reading; lineHeight: 1.35; bottomPadding: 8 }
                Repeater {
                    model: v.ledger
                    Item { width: parent.width; height: 30
                        Label { width: 150; text: modelData.when; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
                        Label { x: 156; width: 220; text: modelData.why; anchors.verticalCenter: parent.verticalCenter }
                        Label { x: 384; width: parent.width - x; text: modelData.host; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter } }
                }
            }
            Column {
                visible: v.tab === 5; width: parent.width
                SetRow { text: hush.t.calendar_address; note: hush.t.calendar_hint; Row { spacing: 4; Field { width: 240; text: v.s.calendar; echoMode: activeFocus ? TextInput.Normal : TextInput.Password; onEditingFinished: if (text.trim() !== v.s.calendar) hush.set("calendar", text.trim()) } Btn { icon_: "file"; tip: hush.t.calendar_file; anchors.verticalCenter: parent.verticalCenter; onClicked: ics.open() } } }
                SetRow { text: hush.t.copies; note: v.s.copies || hush.t.copies_hint
                    Row { spacing: 4; Btn { visible: !!v.s.copies; icon_: "close"; tip: hush.t.stop; onClicked: hush.copyTo("") } Btn { text: hush.t.choose_folder; kind: "soft"; onClicked: into.open() } } }
                SetRow { text: hush.t.mcp_title; note: hush.t.mcp_body; Btn { text: hush.t.copy_config; kind: "soft"; onClicked: hush.copyMcp() } }
                SetRow { text: hush.t.allow_changes; note: hush.t.allow_hint; Toggle { checked: v.s.mcp_changes; onToggled: hush.set("mcp_changes", checked); Accessible.name: hush.t.allow_changes } }
                SetRow { text: hush.t.webhook_title; Column { spacing: 6; Field { width: 280; placeholderText: "https://"; text: v.s.hook_url; onEditingFinished: hush.set("hook_url", text.trim()) } Field { width: 280; echoMode: TextInput.Password; placeholderText: hush.t.webhook_secret_hint; onEditingFinished: hush.setHookSecret(text) } } }
            }
        }
    }
    FolderDialog { id: into; onAccepted: hush.copyTo(selectedFolder) }
    FileDialog { id: put; fileMode: FileDialog.SaveFile; defaultSuffix: "zip"; nameFilters: ["Hush (*.zip)"]; currentFile: "file:Hush-" + new Date().toISOString().slice(0, 10) + ".zip"; onAccepted: hush.backup(selectedFile) }
    FileDialog { id: bring; nameFilters: ["Hush (*.zip)"]; onAccepted: hush.bringBack(selectedFile) }
    FileDialog { id: ics; nameFilters: ["iCalendar (*.ics)"]; onAccepted: hush.openCalendar(selectedFile) }
    Dialogue {
        id: style; property string key
        title: key ? hush.t.edit : hush.t.new_style; body: hush.t.style_body; canConfirm: styleName.text.trim() !== "" && styleText.text.trim() !== ""
        onOpened: styleName.forceActiveFocus()
        onConfirmed: hush.saveTemplate(key, styleName.text, styleText.text)
        Field { id: styleName; width: parent.width; placeholderText: hush.t.style_name }
        Rectangle { width: parent.width; height: 140; radius: 10; color: Theme.lift; border.color: Theme.rule; Area { id: styleText; hint: hush.t.custom_style; anchors { fill: parent; margins: 12 } } }
    }
}
