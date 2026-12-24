import QtQuick
import "."

// A glyph from the icon font that Windows itself uses.
Text {
    property string name
    property int size: 20
    readonly property var glyphs: ({
        home: "\uE80F", tasks: "\uE9D5", sessions: "\uE81C", agents: "\uE99A", settings: "\uE713", play: "\uE768", stop: "\uE71A",
        file: "\uE8A5", folder: "\uE8B7", good: "\uE73E", warn: "\uE814", bad: "\uE711", add: "\uE710", clock: "\uE823", sync: "\uE895",
        search: "\uE721", save: "\uE74E", down: "\uE70D", back: "\uE72B", close: "\uE711", info: "\uE946", update: "\uE896", restore: "\uE777",
        edit: "\uE70F", merge: "\uE8DE", money: "\uE8EC", power: "\uE7E8", lock: "\uE72E", next: "\uE76C", person: "\uE77B"
    })
    text: glyphs[name] ?? ""
    font.family: Qt.fontFamilies().includes("Segoe Fluent Icons") ? "Segoe Fluent Icons" : "Segoe MDL2 Assets"
    font.pixelSize: size
    color: Theme.text
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
    Accessible.ignored: true
}
