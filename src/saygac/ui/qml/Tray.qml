import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import "."

// The small window next to the clock: what today cost, by agent.
Window {
    id: root
    required property var app
    readonly property var now: app.tray
    signal openApp()
    signal startTask()
    title: "Saygac"
    width: 340
    height: content.implicitHeight + 32
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: Theme.base
    onActiveChanged: if (!active) hide()

    Shortcut { sequence: "Esc"; onActivated: root.hide() }

    ColumnLayout {
        id: content
        x: 16; y: 16
        width: parent.width - 32
        spacing: 12
        RowLayout {
            spacing: 8
            Caption { text: qsTr("Today, at API prices"); Layout.fillWidth: true }
            Caption { text: qsTr("%1 tokens").arg(root.now.tokens); wrapMode: Text.NoWrap }
        }
        Title { text: root.now.cost; font.pixelSize: 34; wrapMode: Text.NoWrap; Layout.topMargin: -10 }
        Rows {
            id: used
            rows: root.now.agents
            RowLayout {
                required property int index
                readonly property var modelData: used.at(index)
                spacing: 8
                Dots { colours: modelData.colours }
                Body { text: modelData.name; wrapMode: Text.NoWrap; elide: Text.ElideRight; Layout.fillWidth: true }
                Body { text: modelData.cost; wrapMode: Text.NoWrap; color: modelData.tokens ? Theme.text : Theme.muted }
            }
        }
        Caption { visible: root.now.agents.length === 0; text: qsTr("Nothing was used today yet."); Layout.fillWidth: true }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
        RowLayout {
            spacing: 8
            Caption { text: qsTr("This month"); Layout.fillWidth: true }
            Caption { text: root.app.budget > 0 ? qsTr("%1 of %2").arg(root.now.spent).arg(root.now.budgetText) : root.now.spent; wrapMode: Text.NoWrap }
        }
        ProgressBar { visible: root.app.budget > 0; value: root.app.budget ? Math.min(1, root.now.spentUsd / root.app.budget) : 0; Layout.fillWidth: true; Accessible.name: qsTr("Budget used") }
        Rectangle {
            visible: !!root.now.running
            Layout.fillWidth: true
            implicitHeight: 56
            radius: 4
            color: Theme.raised
            border.color: Theme.cardLine
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 8
                spacing: 8
                ColumnLayout {
                    spacing: 2
                    Body { text: root.now.running?.name ?? ""; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                    Caption { text: root.now.running ? qsTr("Running  ·  %1").arg(root.now.running.cost) : ""; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                }
                Button { text: qsTr("Stop"); onClicked: root.app.stopTask() }
            }
        }
        RowLayout {
            spacing: 8
            uniformCellSizes: true
            Button { visible: !root.now.running; text: qsTr("Start a task"); Layout.fillWidth: true; onClicked: root.startTask() }
            Button { text: qsTr("Open Saygac"); highlighted: true; Layout.fillWidth: true; onClicked: root.openApp() }
        }
    }
}
