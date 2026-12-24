import QtQuick

// One dot per agent. The names are always written next to them too.
Row {
    id: root
    property var colours: []
    spacing: 4
    Repeater {
        model: root.colours
        Rectangle { required property var modelData; width: 8; height: 8; radius: 4; color: modelData }
    }
}
