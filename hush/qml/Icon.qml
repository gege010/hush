import QtQuick

Image {
    id: icon
    property string name
    property color tint: Theme.ink
    property int size: 18
    readonly property var shapes: ({
        back: "M16 10H4M9 5l-5 5 5 5", next: "M4 10h12M11 5l5 5-5 5", undo: "M7 5 3.500 8.500 7 12M4 8.500h8a4 4 0 0 1 0 8H8", side: "M3 4.500h14v11H3zM8 4.500v11", mark: "M6 3.500h8v13l-4-3.200-4 3.200z", covers: "M3.500 3.500h5.500v5.500H3.500zM11 3.500h5.500v5.500H11zM3.500 11h5.500v5.500H3.500zM11 11h5.500v5.500H11z", moon: "M15.500 12A6.500 6.500 0 0 1 8 4.500a6.500 6.500 0 1 0 7.500 7.500z", sun: "M10 6.800a3.200 3.200 0 1 0 0 6.400 3.200 3.200 0 0 0 0-6.400zM10 2.500v1.300M10 16.200v1.300M2.500 10h1.300M16.200 10h1.300M4.700 4.700l.900.900M14.400 14.400l.900.900M4.700 15.300l.900-.900M14.400 5.600l.900-.900", room: "M4 17V6.500C4 4.500 6.500 3 10 3s6 1.500 6 3.500V17M2.500 17h15M12.500 10.500h.010",
        home: "M3 9.5 10 3.5l7 6V16a1 1 0 0 1-1 1h-3.5v-4.5h-5V17H4a1 1 0 0 1-1-1z",
        list: "M3.5 5h13M3.5 10h13M3.5 15h8", tasks: "M3.5 5.5 5 7l2.5-3M3.5 13 5 14.500l2.500-3M10.500 5.500h6M10.500 13h6",
        ask: "M4 4h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H9l-4 3v-3H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z", settings: "M3.500 6H9M13 6h3.500M3.500 14H7M11 14h5.500M11 4v4M9 12v4",
        folder: "M3 15.500v-11h5l1.500 2H17v9z", search: "M9 3.500a5.500 5.500 0 1 0 0 11 5.500 5.500 0 0 0 0-11zM13 13l3.500 3.500", plus: "M10 4v12M4 10h12", close: "M5 5l10 10M15 5 5 15",
        restore: "M4 10a6 6 0 1 0 1.800-4.300M4 3.500V7h3.500", calendar: "M3.500 5h13v11.500h-13zM3.500 8.500h13M7 3v3.500M13 3v3.500", play: "M6 4l10 6-10 6z", pause: "M7 4.500v11M13 4.500v11", check: "M4 10.500 8 14.500 16 6", more: "M5 10h.01M10 10h.01M15 10h.01", chevron: "M6 8l4 4 4-4", trash: "M4 6h12M8 6V4h4v2M5.500 6l.700 10.500h7.600L14.500 6",
        edit: "M4 16l.700-3L13 4.700l2.300 2.300L7 15.300z", copy: "M7 7h9v9H7zM4 13V4h9", export: "M10 12.500V3.500M6.500 6.500 10 3l3.500 3.500M4 12v4.500h12V12", people: "M7.500 9.500a2.750 2.750 0 1 0 0-5.500 2.750 2.750 0 0 0 0 5.500zM2.500 16c0-2.700 2-4.200 5-4.200s5 1.500 5 4.200M13 4.300a2.750 2.750 0 0 1 0 5M14.500 12c1.900.500 3 1.900 3 4",
        quiet: "M2.500 10H6c1 0 1-4.500 2-4.500S9 14 10 14s1-4 2-4h5.500", hush: "M3 8v4h2.800L9.500 15V5L5.800 8zM12.800 8l4 4M16.800 8l-4 4", link: "M8.500 11.500l3-3M9 6.500l1.500-1.500a3.200 3.200 0 0 1 4.500 4.500L13.500 11M6.500 9 5 10.500a3.200 3.200 0 0 0 4.500 4.500L11 13.500", send: "M10 16V4.500M5 9.500l5-5 5 5", clock: "M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM10 6v4l2.500 2", stop: "M6 6h8v8H6z", file: "M5 3h6.500L15 6.500V17H5zM11 3v4h4", mic: "M10 3a2.300 2.300 0 0 0-2.300 2.300v4.400a2.300 2.300 0 0 0 4.600 0V5.300A2.300 2.300 0 0 0 10 3zM5 9.500a5 5 0 0 0 10 0M10 14.500V17"
    })
    width: size; height: size
    sourceSize: Qt.size(size * 2, size * 2)
    source: !shapes[name] ? "" : "data:image/svg+xml;utf8," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="' + (name === "play" ? tint : "none")
            + '" stroke="' + tint + '" stroke-width="' + (name === "more" ? 2.2 : 1.6) + '" stroke-linecap="round" stroke-linejoin="round"><path d="' + (shapes[name] || "") + '"/></svg>')
}
