import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

Page {
    id: root
    required property var app
    readonly property var h: app.home
    signal openTask(string key)
    signal startTask()
    title: qsTr("Home")
    corner: [
        Button {
            flat: true
            text: qsTr("Report a problem")
            ToolTip.visible: hovered
            ToolTip.text: qsTr("Opens GitHub Issues in your browser. Everyone can read them, so leave out private data.")
            onClicked: Qt.openUrlExternally("https://github.com/srxnvseid/saygac/issues")
        },
        Span { app: root.app },
        Button { visible: !root.h.running; text: qsTr("Start a task"); highlighted: true; onClicked: root.startTask() }
    ]

    Rectangle {
        visible: !!root.h.running
        Layout.fillWidth: true
        Layout.bottomMargin: 8
        implicitHeight: 72
        radius: 6
        color: Theme.raised
        border.color: Theme.accent
        RowLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 14
            Icon { name: "clock"; color: Theme.accent }
            ColumnLayout {
                spacing: 2
                Body { text: root.h.running?.name ?? ""; textFormat: Text.PlainText; font.weight: Font.DemiBold; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                Caption { text: root.h.running ? qsTr("Running since %1  ·  %2  ·  %3 tokens").arg(root.h.running.since).arg(root.h.running.project).arg(root.h.running.tokens) : ""; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
            }
            Title { text: root.h.running?.cost ?? ""; font.pixelSize: 20; wrapMode: Text.NoWrap }
            Button { visible: !!root.h.running?.used; text: qsTr("Details"); onClicked: root.openTask(root.h.running.key) }
            Button { text: qsTr("Stop"); highlighted: true; onClicked: root.app.stopTask() }
        }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: big.implicitHeight + 40
        radius: 6
        color: Theme.card
        border.color: Theme.cardLine
        ColumnLayout {
            id: big
            x: 20; y: 20
            width: parent.width - 40
            spacing: 18
            GridLayout {
                Layout.fillWidth: true
                columns: big.width > 720 ? 2 : 1
                columnSpacing: 32
                rowSpacing: 14
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    Title { text: root.h.cost; font.pixelSize: 40; wrapMode: Text.NoWrap }
                    Caption { text: qsTr("at API prices"); wrapMode: Text.NoWrap }
                }
                RowLayout {
                  spacing: 32
                  Layout.fillWidth: false
                  Layout.alignment: Qt.AlignBottom | (big.width > 720 ? Qt.AlignRight : Qt.AlignLeft)
                  Rows {
                    id: sums
                    rows: [{ a: root.h.tokens, b: qsTr("tokens") }, { a: root.h.cached || "0%", b: qsTr("of input from cache") }, { a: root.h.sessions, b: qsTr("sessions") }, { a: root.h.active, b: qsTr("active, estimated") }]
                    ColumnLayout {
                        required property int index
                        readonly property var modelData: sums.at(index)
                        Layout.fillWidth: false
                        Layout.alignment: Qt.AlignBottom
                        spacing: 0
                        Title { text: modelData.a; font.pixelSize: 18; wrapMode: Text.NoWrap }
                        Caption { text: modelData.b; wrapMode: Text.NoWrap }
                    }
                  }
                }
            }
            Bars { bars: root.h.bars; Layout.fillWidth: true }
            Flow {
                Layout.fillWidth: true
                spacing: 20
                Rows {
                    id: used
                    rows: root.h.agents
                    Row {
                        required property int index
                        readonly property var modelData: used.at(index)
                        spacing: 7
                        Dots { colours: modelData.colours; anchors.verticalCenter: parent.verticalCenter }
                        Caption { text: modelData.name + "  " + modelData.cost; wrapMode: Text.NoWrap }
                    }
                }
            }
        }
    }
    Caption {
        Layout.fillWidth: true
        Layout.topMargin: 6
        text: qsTr("This is what the same tokens cost through the API. With a subscription you pay your plan instead, so this is not your bill.")
            + (root.h.unpriced ? " " + qsTr("%1 responses are not in the total, because the price of their model is not known. Add it under Agents.").arg(root.h.unpriced) : "")
    }

    Card {
        visible: root.app.budget > 0
        Layout.topMargin: 10
        icon: "money"
        iconColor: root.h.spentUsd >= root.app.budget ? Theme.bad : root.h.spentUsd >= root.app.budget * 0.8 ? Theme.warn : Theme.text
        title: qsTr("%1 of %2 this month").arg(root.h.spent).arg(root.h.budgetText)
        detail: root.h.spentUsd >= root.app.budget ? qsTr("The budget is used up.") : qsTr("Monthly budget, at API prices")
        ProgressBar { from: 0; to: 1; value: root.app.budget ? Math.min(1, root.h.spentUsd / root.app.budget) : 0; Layout.preferredWidth: 220; Accessible.name: qsTr("Budget used") }
    }

    Card {
        visible: !!root.h.paid
        Layout.topMargin: root.app.budget > 0 ? 0 : 10
        icon: "money"
        title: qsTr("You pay %1 this month, and your use so far is worth %2").arg(root.h.paid).arg(root.h.worth)
        detail: qsTr("At API prices that is %1 for %2.").arg(root.h.times).arg(root.h.paidFor)
    }

    Group { visible: root.h.live.length > 0; text: qsTr("Working now") }
    Rows {
        id: liveRows
        rows: root.h.live
        Line {
            required property int index
            readonly property var modelData: liveRows.at(index)
            item: modelData
            live: true
            detail: modelData.agents + "  ·  " + modelData.projects + "  ·  " + modelData.models
            Layout.fillWidth: true
            onClicked: root.openTask(modelData.key)
        }
    }

    Group { visible: root.h.top.length > 0; text: qsTr("Most expensive tasks") }
    Rows {
        id: topRows
        rows: root.h.top
        Line {
            required property int index
            readonly property var modelData: topRows.at(index)
            item: modelData
            detail: [modelData.agents, modelData.projects, modelData.share ? qsTr("paid about %1").arg(modelData.share) : "", modelData.when].filter(x => x).join("  ·  ")
            Layout.fillWidth: true
            onClicked: root.openTask(modelData.key)
        }
    }
    RowLayout {
        visible: root.app.loading
        Layout.topMargin: 20
        spacing: 12
        BusyIndicator { implicitWidth: 28; implicitHeight: 28 }
        Body { text: qsTr("Reading the logs of your agents for the first time") }
    }
    Body {
        visible: root.h.empty && !root.app.loading
        Layout.topMargin: 20
        Layout.fillWidth: true
        color: Theme.muted
        text: qsTr("Nothing was used in this period. Work with one of your agents and it shows up here within seconds.")
    }
}
