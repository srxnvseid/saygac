import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

ListPage {
    id: root
    required property var app
    signal openTask(string key)
    signal startTask()
    title: qsTr("Tasks")
    empty: search.text ? qsTr("No task matches your search in this period.") : qsTr("No tasks in this period.")
    property int seen: -1
    function refresh() { if (visible) { seen = app.turn; rows = app.tasks(search.text, sort.currentValue ?? "recent") } }
    onVisibleChanged: if (seen !== app.turn) refresh()  // nothing new, nothing to build again
    Component.onCompleted: refresh()
    Connections { target: root.app; function onChanged() { root.refresh() } }

    TextField { id: search; placeholderText: qsTr("Search tasks, folders and agents"); Layout.fillWidth: true; Accessible.name: placeholderText; onTextChanged: root.refresh() }
    ComboBox {
        id: sort
        model: [{ key: "recent", text: qsTr("Newest first") }, { key: "cost", text: qsTr("Most expensive") }]
        textRole: "text"; valueRole: "key"
        implicitWidth: 160
        Accessible.name: qsTr("Order")
        onCurrentValueChanged: { root.refresh(); root.list.positionViewAtBeginning() }
    }
    Span { app: root.app }
    Button { text: qsTr("Start a task"); highlighted: true; enabled: !root.app.running; onClicked: root.startTask() }

    delegate: Line {
        required property int index
        readonly property var modelData: root.at(index)
        width: ListView.view.width - 12
        item: modelData
        detail: [modelData.agents, modelData.projects, modelData.share ? qsTr("paid about %1").arg(modelData.share) : "", modelData.sessions > 1 ? qsTr("%1 sessions").arg(modelData.sessions) : "", modelData.when].filter(x => x).join("  ·  ")
        onClicked: root.openTask(modelData.key)
    }
}
