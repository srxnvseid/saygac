import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

// Everything about one task.
Page {
    id: root
    required property var app
    property string key
    property var t: ({})
    signal closed()
    signal go(string key)
    function refresh() {
        if (!key) return
        const found = app.task(key)
        if (found.key) t = found
        else closed()
    }
    onKeyChanged: { edit.visible = false; refresh(); if (contentItem) contentItem.contentY = 0 }
    Connections { target: root.app; function onChanged() { root.refresh() } }

    RowLayout {
        spacing: 8
        Layout.fillWidth: true
        ToolButton { contentItem: Icon { name: "back"; size: 16 } implicitWidth: 40; implicitHeight: 36; Accessible.name: qsTr("Back"); onClicked: root.closed() }
        Title { visible: !edit.visible; text: root.t.name ?? ""; textFormat: Text.PlainText; maximumLineCount: 2; elide: Text.ElideRight; Layout.fillWidth: true }
        TextField {
            id: edit
            visible: false
            maximumLength: 160
            Layout.fillWidth: true
            Accessible.name: qsTr("Task name")
            onAccepted: { visible = false; root.app.rename(root.key, text) }
            Keys.onEscapePressed: visible = false
        }
        Button { visible: edit.visible; text: qsTr("Save"); highlighted: true; onClicked: edit.accepted() }
        Button { visible: !edit.visible; text: qsTr("Rename"); onClicked: { edit.text = root.t.name; edit.visible = true; edit.forceActiveFocus(); edit.selectAll() } }
        Button { text: qsTr("Merge"); onClicked: picker.open() }
    }
    Caption {
        Layout.fillWidth: true
        Layout.leftMargin: 48
        Layout.bottomMargin: 12
        textFormat: Text.PlainText
        text: [root.t.agents, root.t.projects, qsTr("%1 to %2").arg(root.t.began ?? "").arg(root.t.when ?? "")].join("  ·  ")
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: sums.implicitHeight + 40
        radius: 6
        color: Theme.card
        border.color: Theme.cardLine
        ColumnLayout {
            id: sums
            x: 20; y: 20
            width: parent.width - 40
            spacing: 16
            RowLayout {
                spacing: 32
                ColumnLayout {
                    spacing: 0
                    Title { text: root.t.cost ?? ""; font.pixelSize: 36; wrapMode: Text.NoWrap }
                    Caption { text: root.t.tokens ? qsTr("at API prices") : qsTr("This agent keeps no token numbers on this PC"); wrapMode: Text.NoWrap }
                }
                Item { Layout.fillWidth: true }
                Rows {
                    id: facts
                    rows: root.t.tokens ? [{ a: root.t.tokens, b: qsTr("tokens") }, { a: root.t.count, b: qsTr("responses") }, { a: root.t.active, b: qsTr("active, estimated") }] : []
                    ColumnLayout {
                        required property int index
                        readonly property var modelData: facts.at(index)
                        Layout.fillWidth: false
                        Layout.alignment: Qt.AlignBottom
                        spacing: 0
                        Title { text: modelData.a; font.pixelSize: 18; wrapMode: Text.NoWrap }
                        Caption { text: modelData.b; wrapMode: Text.NoWrap }
                    }
                }
            }
            Caption {
                visible: !!root.t.share
                Layout.fillWidth: true
                text: qsTr("Its share of what you pay is about %1. This is an estimate: the price of each month is split among the tasks of that month by their cost at API prices, so it still changes until the month is over.").arg(root.t.share ?? "")
            }
            ColumnLayout {
                visible: !!root.t.tokens
                spacing: 8
                Layout.fillWidth: true
                Rows {
                    id: parts
                    rows: root.t.split ?? []
                    RowLayout {
                        id: part
                        required property int index
                        readonly property var modelData: parts.at(index)
                        spacing: 16
                        Layout.fillWidth: true
                        Caption { text: part.modelData.name; color: Theme.text; wrapMode: Text.NoWrap; Layout.preferredWidth: 120 }
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 6
                            radius: 3
                            color: Theme.line
                            Rectangle { width: Math.max(part.modelData.share > 0 ? 3 : 0, parent.width * part.modelData.share); height: 6; radius: 3; color: Theme.accent }
                        }
                        Caption { text: part.modelData.text; color: Theme.text; wrapMode: Text.NoWrap; horizontalAlignment: Text.AlignRight; Layout.preferredWidth: 60 }
                    }
                }
            }
        }
    }

    Group { visible: (root.t.modelList ?? []).length > 0; text: qsTr("Models") }
    Rows {
        id: used
        rows: root.t.modelList ?? []
        Card {
            required property int index
            readonly property var modelData: used.at(index)
            title: modelData.name
            detail: qsTr("%1  ·  %2 responses  ·  %3 tokens").arg(modelData.agents).arg(modelData.count).arg(modelData.tokens)
            Body { text: modelData.cost; font.weight: Font.DemiBold; wrapMode: Text.NoWrap }
        }
    }

    Group { text: qsTr("Sessions") }
    Rows {
        id: inside
        rows: root.t.sessionList ?? []
        Line {
            required property int index
            readonly property var modelData: inside.at(index)
            item: modelData
            live: modelData.live
            detail: [modelData.agents, modelData.models, modelData.active, modelData.when].filter(x => x).join("  ·  ")
            Layout.fillWidth: true
            hoverEnabled: false
            focusPolicy: Qt.NoFocus
            ToolButton {
                contentItem: Icon { name: modelData.moved ? "restore" : "merge"; size: 16 }
                implicitWidth: 36; implicitHeight: 36
                Accessible.name: modelData.moved ? qsTr("Put back where it was") : qsTr("Move to another task")
                ToolTip.visible: hovered
                ToolTip.text: Accessible.name
                onClicked: { if (modelData.moved) root.app.moveSession(modelData.agent, modelData.id, ""); else { mover.session = modelData; mover.open() } }
            }
        }
    }

    RowLayout {
        Layout.topMargin: 18
        spacing: 8
        Button { visible: !!root.t.changed; text: qsTr("Undo merges and moves"); onClicked: root.app.split(root.key) }
        Button { visible: root.t.kind === "timed"; text: qsTr("Delete this task"); onClicked: sure.open() }
    }

    TaskPicker {
        id: picker
        app: root.app
        without: root.key
        title: qsTr("Merge into")
        onPicked: into => { const from = root.key; root.go(into); root.app.merge(from, into) }
    }
    TaskPicker {
        id: mover
        property var session: null
        app: root.app
        without: root.key
        title: qsTr("Move this session to")
        onPicked: key => root.app.moveSession(session.agent, session.id, key)
    }
    Dialog {
        id: sure
        anchors.centerIn: Overlay.overlay
        width: 420
        modal: true
        title: qsTr("Delete this task?")
        Body { width: parent.width; text: qsTr("Its usage stays in the log and goes back to the branch or session it came from.") }
        footer: DialogButtonBox {
            Button { text: qsTr("Delete"); DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole }
            Button { text: qsTr("Cancel"); DialogButtonBox.buttonRole: DialogButtonBox.RejectRole }
        }
        onAccepted: { const k = root.key; root.closed(); root.app.removeTask(k) }
    }
}
