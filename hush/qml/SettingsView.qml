import QtQuick
import QtQuick.Dialogs
import QtQuick.Templates as T

Item {
    id: v
    property int tab: 0
    property var ledger: []
    readonly property var s: hush.settings
    onTabChanged: if (tab === 3) ledger = hush.ledger()
    Label { x: 48; y: 38; text: hush.t.settings; font.pixelSize: 28; font.weight: Font.Medium; font.letterSpacing: -0.5 }
    Tabs { x: 48; y: 88; names: [hush.t.general, hush.t.recording_tab, hush.t.models, hush.t.privacy, hush.t.connections]; current: v.tab; onPicked: i => v.tab = i }
    Flickable {
        anchors { fill: parent; topMargin: 134 }
        contentHeight: pages.height + 40; clip: true
        boundsBehavior: Flickable.StopAtBounds
        T.ScrollBar.vertical: Bar {}
        Item {
            id: pages
            x: 48; width: Math.min(700, parent.width - 96); height: children[v.tab].height
            Column {
                visible: v.tab === 0; width: parent.width
                SetRow { text: hush.t.ui_language; Pick { value: v.s.ui_language; options: [{ id: "", name: hush.t.system }, { id: "id", name: "Bahasa Indonesia" }, { id: "en", name: "English" }]; onPicked: id => hush.set("ui_language", id) } }
                SetRow { text: hush.t.appearance; Pick { value: v.s.appearance; options: [{ id: "system", name: hush.t.system }, { id: "light", name: hush.t.light }, { id: "dark", name: hush.t.dark }]; onPicked: id => hush.set("appearance", id) } }
                SetRow { text: hush.t.your_name; Field { text: v.s.name; placeholderText: hush.t.me; onEditingFinished: hush.set("name", text.trim()) } }
                SetRow { text: hush.t.auto_notes; Toggle { checked: v.s.auto_notes; onToggled: hush.set("auto_notes", checked); Accessible.name: hush.t.auto_notes } }
                SetRow { text: hush.t.language; Pick { value: v.s.notes_language; options: [{ id: "auto", name: hush.t.auto }, { id: "id", name: "Bahasa Indonesia" }, { id: "en", name: "English" }]; onPicked: id => hush.set("notes_language", id) } }
                SetRow { text: hush.t.template; Pick { value: v.s.template; options: hush.templates; onPicked: id => hush.set("template", id) } }
                SetRow { visible: v.s.template === "custom"; text: hush.t.custom_style; Field { width: 320; text: v.s.custom_style; onEditingFinished: hush.set("custom_style", text) } }
            }
            Column {
                visible: v.tab === 1; width: parent.width
                SetRow { text: hush.t.spoken_language; Pick { value: v.s.language; options: [{ id: "", name: hush.t.auto_detect }, { id: "id", name: "Bahasa Indonesia" }, { id: "en", name: "English" }, { id: "jw", name: "Basa Jawa" }, { id: "su", name: "Basa Sunda" }, { id: "ms", name: "Bahasa Melayu" }, { id: "ar", name: "العربية" }, { id: "zh", name: "中文" }, { id: "ja", name: "日本語" }, { id: "ko", name: "한국어" }, { id: "es", name: "Español" }, { id: "fr", name: "Français" }, { id: "de", name: "Deutsch" }, { id: "pt", name: "Português" }, { id: "nl", name: "Nederlands" }, { id: "hi", name: "हिन्दी" }]; onPicked: id => hush.set("language", id) } }
                SetRow { text: hush.t.vocabulary; note: hush.t.vocabulary_hint; Field { width: 300; text: v.s.vocabulary; onEditingFinished: hush.set("vocabulary", text) } }
                SetRow { text: hush.t.live_transcript; Toggle { checked: v.s.live; onToggled: hush.set("live", checked); Accessible.name: hush.t.live_transcript } }
                SetRow { text: hush.t.diarize; Toggle { checked: v.s.diarize; onToggled: hush.set("diarize", checked); Accessible.name: hush.t.diarize } }
                SetRow { text: hush.t.keep_audio; Toggle { checked: v.s.keep_audio; onToggled: hush.set("keep_audio", checked); Accessible.name: hush.t.keep_audio } }
                SetRow { visible: v.s.can_detect; text: hush.t.detect; Toggle { checked: v.s.detect; onToggled: hush.set("detect", checked); Accessible.name: hush.t.detect } }
                SetRow { visible: v.s.can_detect; text: hush.t.auto_stop; Toggle { checked: v.s.auto_stop; enabled: v.s.detect; onToggled: hush.set("auto_stop", checked); Accessible.name: hush.t.auto_stop } }
                SetRow { visible: v.s.can_dictate; text: hush.t.dictation; note: hush.t.dictation_hint.replace("{0}", v.s.hotkey); Toggle { checked: v.s.dictation; onToggled: hush.set("dictation", checked); Accessible.name: hush.t.dictation } }
            }
            Column {
                visible: v.tab === 2; width: parent.width
                Label { text: hush.t.notes_model; font.pixelSize: 17; font.weight: Font.DemiBold; topPadding: 6; bottomPadding: 4 }
                Repeater { model: hush.models.filter(m => m.kind === "notes"); ModelRow { m: modelData } }
                Label { text: hush.t.speech_model; font.pixelSize: 17; font.weight: Font.DemiBold; topPadding: 28; bottomPadding: 4 }
                Repeater { model: hush.models.filter(m => m.kind === "speech"); ModelRow { m: modelData } }
                Item { width: 1; height: 24 }
                Repeater { model: hush.models.filter(m => m.kind === "voices" || m.kind === "engine"); ModelRow { m: modelData } }
            }
            Column {
                visible: v.tab === 3; width: parent.width; spacing: 10
                Label { text: hush.t.privacy_title; width: parent.width; wrapMode: Text.Wrap; font.pixelSize: 22; font.weight: Font.Medium; topPadding: 6 }
                Label { text: v.ledger.length ? hush.t.privacy_body : hush.t.ledger_empty; width: parent.width; wrapMode: Text.Wrap; color: Theme.soft; font.pixelSize: Theme.reading; lineHeight: 1.35; bottomPadding: 8 }
                Repeater {
                    model: v.ledger
                    Item { width: parent.width; height: 30
                        Label { width: 150; text: modelData.when; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter }
                        Label { x: 156; width: 220; text: modelData.why; anchors.verticalCenter: parent.verticalCenter }
                        Label { x: 384; width: parent.width - x; text: modelData.host; color: Theme.soft; anchors.verticalCenter: parent.verticalCenter } }
                }
                Btn { text: hush.t.open_library; icon_: "folder"; kind: "soft"; onClicked: hush.showFiles("") }
            }
            Column {
                visible: v.tab === 4; width: parent.width
                SetRow { text: hush.t.calendar_address; note: hush.t.calendar_hint; Row { spacing: 4; Field { width: 240; text: v.s.calendar; echoMode: activeFocus ? TextInput.Normal : TextInput.Password; onEditingFinished: if (text.trim() !== v.s.calendar) hush.set("calendar", text.trim()) } Btn { icon_: "file"; tip: hush.t.calendar_file; anchors.verticalCenter: parent.verticalCenter; onClicked: ics.open() } } }
                SetRow { text: hush.t.mcp_title; note: hush.t.mcp_body; Btn { text: hush.t.copy_config; kind: "soft"; onClicked: hush.copyMcp() } }
                SetRow { text: hush.t.webhook_title; Column { spacing: 6; Field { width: 280; placeholderText: "https://"; text: v.s.hook_url; onEditingFinished: hush.set("hook_url", text.trim()) } Field { width: 280; echoMode: TextInput.Password; placeholderText: hush.t.webhook_secret_hint; onEditingFinished: hush.setHookSecret(text) } } }
            }
        }
    }
    FileDialog { id: ics; nameFilters: ["iCalendar (*.ics)"]; onAccepted: hush.openCalendar(selectedFile) }
}
