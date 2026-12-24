import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

Dialog {
    id: root
    required property var app
    title: qsTr("Start a task")
    anchors.centerIn: Overlay.overlay
    width: Math.min(480, parent ? parent.width - 40 : 480)
    modal: true
    onOpened: { place.model = app.projects(); place.currentIndex = 0; name.clear(); name.forceActiveFocus() }
    onAccepted: app.startTask(name.text, place.currentValue)
    ColumnLayout {
        width: parent.width
        spacing: 8
        Body { text: qsTr("What are you going to do?") }
        TextField { id: name; placeholderText: qsTr("For example: Fix the login"); maximumLength: 160; Layout.fillWidth: true; Accessible.name: qsTr("Task name"); onAccepted: if (text.trim()) root.accept() }
        Body { text: qsTr("Folder"); Layout.topMargin: 6 }
        ComboBox { id: place; textRole: "text"; valueRole: "key"; Layout.fillWidth: true; Accessible.name: qsTr("Folder") }
        Caption { text: qsTr("Until you stop it, everything any agent does in this folder is logged under this task."); Layout.fillWidth: true }
    }
    footer: DialogButtonBox {
        Button { text: qsTr("Start"); highlighted: true; enabled: name.text.trim() !== ""; DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole }
        Button { text: qsTr("Cancel"); DialogButtonBox.buttonRole: DialogButtonBox.RejectRole }
    }
}
