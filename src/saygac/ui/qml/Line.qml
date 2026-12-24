import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

// A task or a session in a list: name, details, and what it cost.
ItemDelegate {
    id: root
    required property var item
    property string detail
    property bool live: false
    default property alias content: slot.data
    implicitHeight: 62
    leftPadding: 16
    rightPadding: 16
    Accessible.name: item.name + ", " + item.cost
    background: Rectangle {
        radius: 4
        color: root.down ? Theme.raised : root.hovered ? "#242428" : Theme.card
        border.color: root.visualFocus ? Theme.text : Theme.cardLine
        border.width: root.visualFocus ? 2 : 1
    }
    contentItem: RowLayout {
        spacing: 14
        ColumnLayout {
            spacing: 3
            Layout.fillWidth: true
            Body { text: root.item.name; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
            RowLayout {
                spacing: 8
                Dots { colours: root.item.colours }
                Caption { text: root.detail; textFormat: Text.PlainText; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
            }
        }
        Caption { visible: root.live; text: qsTr("Working now"); color: Theme.good; wrapMode: Text.NoWrap }
        ColumnLayout {
            spacing: 3
            Layout.fillWidth: false
            Body { text: root.item.cost; color: root.item.tokens ? Theme.text : Theme.muted; wrapMode: Text.NoWrap; font.weight: Font.DemiBold; Layout.alignment: Qt.AlignRight }
            Caption { visible: root.item.tokens; text: qsTr("%1 tokens").arg(root.item.tokens); wrapMode: Text.NoWrap; Layout.alignment: Qt.AlignRight }
        }
        RowLayout { id: slot; Layout.fillWidth: false; spacing: 4 }
    }
}
