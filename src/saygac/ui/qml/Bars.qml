import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

// Cost over time, stacked by agent.
ColumnLayout {
    id: root
    property var bars: []
    spacing: 6
    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: 130
        spacing: root.bars.length > 40 ? 2 : 4
        Rows {
            id: columns
            rows: root.bars
            Item {
                id: bar
                required property int index
                readonly property var modelData: columns.at(index)
                Layout.fillWidth: true
                Layout.fillHeight: true
                Accessible.role: Accessible.StaticText
                Accessible.name: modelData.text
                HoverHandler { id: hover }
                ToolTip.visible: hover.hovered
                ToolTip.text: modelData.text
                Rectangle { anchors.fill: parent; radius: 3; color: hover.hovered ? Theme.hover : "transparent" }
                Column {
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.min(28, parent.width)
                    spacing: 1
                    Repeater {
                        model: bar.modelData.parts
                        Rectangle { required property var modelData; width: parent.width; height: Math.max(2, modelData.share * 124); radius: 2; color: modelData.colour }
                    }
                }
            }
        }
    }
    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
    RowLayout {
        Layout.fillWidth: true
        Caption { text: root.bars.length ? root.bars[0].name : ""; wrapMode: Text.NoWrap }
        Item { Layout.fillWidth: true }
        Caption { text: root.bars.length ? root.bars[root.bars.length - 1].name : ""; wrapMode: Text.NoWrap }
    }
}
