import QtQuick
import QtQuick.Controls
import "."

// The period every number on the page is about.
ComboBox {
    id: root
    required property var app
    model: [{ key: "today", text: qsTr("Today") }, { key: "week", text: qsTr("Last 7 days") }, { key: "month", text: qsTr("Last 30 days") }, { key: "all", text: qsTr("All time") }]
    textRole: "text"
    valueRole: "key"
    implicitWidth: 150
    Accessible.name: qsTr("Period")
    function follow() { currentIndex = indexOfValue(app.span) }
    Component.onCompleted: follow()
    Connections { target: root.app; function onChanged() { root.follow() } }
    onActivated: app.span = currentValue
}
