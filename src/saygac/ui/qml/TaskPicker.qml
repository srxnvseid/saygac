import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

// Choose a task to put something into.
Dialog {
    id: root
    required property var app
    property string without
    signal picked(string key)
    anchors.centerIn: Overlay.overlay
    width: Math.min(520, parent ? parent.width - 40 : 520)
    height: Math.min(520, parent ? parent.height - 40 : 520)
    modal: true
    standardButtons: Dialog.Cancel
    onOpened: { search.clear(); search.forceActiveFocus() }
    ColumnLayout {
        anchors.fill: parent
        spacing: 10
        TextField { id: search; placeholderText: qsTr("Search tasks"); Layout.fillWidth: true; Accessible.name: placeholderText }
        ListView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 2
            model: root.visible ? root.app.allTasks(search.text).filter(t => t.key !== root.without) : []
            ScrollBar.vertical: ScrollBar {}
            delegate: ItemDelegate {
                id: row
                required property var modelData
                width: ListView.view.width
                Accessible.name: modelData.name
                contentItem: ColumnLayout {
                    spacing: 1
                    Body { text: row.modelData.name; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                    Caption { text: row.modelData.projects + "  ·  " + row.modelData.when; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                }
                onClicked: { root.close(); root.picked(modelData.key) }
            }
        }
    }
}
