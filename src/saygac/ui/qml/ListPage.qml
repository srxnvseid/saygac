import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

// A page that is one long list. Only the rows on screen exist, and it stays where it was when the log grows.
Item {
    id: root
    property string title
    property string empty
    property alias list: list
    property alias delegate: list.delegate
    property var rows: []
    default property alias tools: tools.data
    onRowsChanged: { const y = list.contentY; list.model = rows; list.contentY = Math.max(0, Math.min(y, list.contentHeight - list.height)) }

    ColumnLayout {
        x: 32
        y: 24
        width: Math.min(1000, root.width - 64)
        height: root.height - 24
        spacing: 12
        Title { text: root.title }
        RowLayout { id: tools; spacing: 8; Layout.fillWidth: true }
        Body { visible: !root.rows.length; text: root.empty; color: Theme.muted; Layout.fillWidth: true; Layout.topMargin: 20 }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 4
            bottomMargin: 24
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
        }
    }
}
