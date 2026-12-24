import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

ListPage {
    id: root
    required property var app
    signal openTask(string key)
    title: qsTr("Sessions")
    empty: search.text ? qsTr("No session matches your search in this period.") : qsTr("No sessions in this period.")
    property int seen: -1
    function refresh() { if (visible) { seen = app.turn; rows = app.sessions(search.text) } }
    onVisibleChanged: if (seen !== app.turn) refresh()  // nothing new, nothing to build again
    Component.onCompleted: refresh()
    Connections { target: root.app; function onChanged() { root.refresh() } }

    TextField { id: search; placeholderText: qsTr("Search sessions, agents and models"); Layout.fillWidth: true; Accessible.name: placeholderText; onTextChanged: root.refresh() }
    Span { app: root.app }

    delegate: Line {
        required property int index
        readonly property var modelData: root.at(index)
        width: ListView.view.width - 12
        item: modelData
        live: modelData.live
        detail: [modelData.agents, modelData.models, modelData.projects, modelData.active, modelData.when].filter(x => x).join("  ·  ")
        onClicked: root.openTask(modelData.key)
        ToolButton {
            contentItem: Icon { name: "merge"; size: 16 }
            implicitWidth: 36; implicitHeight: 36
            Accessible.name: qsTr("Move to another task")
            ToolTip.visible: hovered
            ToolTip.text: Accessible.name
            onClicked: { picker.session = modelData; picker.open() }
        }
    }
    TaskPicker {
        id: picker
        property var session: null
        app: root.app
        title: qsTr("Move this session to")
        without: session?.key ?? ""
        onPicked: key => root.app.moveSession(session.agent, session.id, key)
    }
}
