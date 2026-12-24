import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

Page {
    id: root
    required property var app
    property var agents: []
    property var models: []
    property var payments: []
    property int seen: -1
    readonly property var labels: ({ input: qsTr("Input"), cache_read: qsTr("Cache read"), cache_write_5m: qsTr("Cache write, short"), cache_write_1h: qsTr("Cache write, long"), output: qsTr("Output") })
    title: qsTr("Agents")
    function refresh() {
        if (!visible) return
        seen = app.turn
        agents = app.agents()
        const pay = app.payments()
        if (JSON.stringify(pay) !== JSON.stringify(payments)) payments = pay
        const next = app.models()
        // keep the price forms open while the numbers above them grow
        if (JSON.stringify(next.map(m => [m.name, m.rates])) !== JSON.stringify(models.map(m => [m.name, m.rates]))) models = next
    }
    onVisibleChanged: if (seen !== app.turn) refresh()  // nothing new, nothing to build again
    Component.onCompleted: refresh()
    Connections { target: root.app; function onChanged() { root.refresh() } }

    Rows {
        id: found
        rows: root.agents.filter(a => a.found)
        Card {
            required property int index
            readonly property var modelData: found.at(index)
            title: modelData.name
            detail: modelData.text
            icon: "agents"
            iconColor: modelData.colour
            Body { text: modelData.cost; font.weight: Font.DemiBold; wrapMode: Text.NoWrap }
            Switch { checked: modelData.on; rightPadding: 0; enabled: !root.app.demo; Accessible.name: qsTr("Log %1").arg(modelData.name); onToggled: root.app.useAgent(modelData.key, checked) }
        }
    }

    Caption {
        readonly property var others: root.agents.filter(a => !a.found).map(a => a.name)
        visible: others.length > 0
        Layout.fillWidth: true
        Layout.topMargin: 4
        text: qsTr("Not found on this PC, and read as soon as you use them: %1.").arg(others.join(", "))
    }

    Group { visible: root.payments.length > 0; text: qsTr("What you really pay") }
    Expander {
        visible: root.payments.length > 0
        icon: "money"
        title: qsTr("Your plans and extra credits")
        detail: qsTr("Type in what you pay, and Saygac shows what your use is worth and the share of each task.")
        GridLayout {
            columns: 3
            columnSpacing: 12
            rowSpacing: 8
            Layout.fillWidth: true
            Caption { text: qsTr("US dollars"); Layout.fillWidth: true }
            Caption { text: qsTr("Plan, each month"); wrapMode: Text.NoWrap; Layout.preferredWidth: 130 }
            Caption { text: qsTr("Extra, this month"); wrapMode: Text.NoWrap; Layout.preferredWidth: 130 }
        }
        Repeater {
            id: pays
            model: root.payments
            RowLayout {
                id: pay
                required property var modelData
                readonly property var typed: [modelData.key, plan.text, extra.text]
                spacing: 12
                Layout.fillWidth: true
                Body { text: pay.modelData.name; Layout.fillWidth: true }
                TextField { id: plan; text: pay.modelData.plan || ""; placeholderText: qsTr("None"); Layout.preferredWidth: 130; Accessible.name: qsTr("Plan of %1 each month").arg(pay.modelData.name) }
                TextField { id: extra; text: pay.modelData.extra || ""; placeholderText: qsTr("None"); Layout.preferredWidth: 130; Accessible.name: qsTr("Extra for %1 this month").arg(pay.modelData.name) }
            }
        }
        Caption { Layout.fillWidth: true; text: qsTr("The first price you save also counts for earlier months. If you change it in a later month, the months before keep the old one.") }
        Button { text: qsTr("Save"); onClicked: root.app.setPayments(root.payments.map((p, i) => pays.itemAt(i).typed)) }
    }

    Group { visible: root.models.length > 0; text: qsTr("Prices of the models you used") }
    Caption { visible: root.models.length > 0; Layout.fillWidth: true; Layout.bottomMargin: 6; text: qsTr("US dollars per million tokens. Change a price if yours is different, and every cost is worked out again. Costs an agent reports itself stay as they are.") }
    Repeater {
        model: root.models
        Expander {
            id: price
            required property var modelData
            readonly property bool known: modelData.rates.length > 0
            property bool used: false  // the form is made when it is first opened: one for every model would hold up the page
            onOpenChanged: if (open) used = true
            icon: !known && modelData.cost === "No price" ? "warn" : "money"
            title: modelData.name
            detail: known ? qsTr("Input $%1, output $%2").arg(modelData.rates[0]).arg(modelData.rates[4]) + (modelData.own ? qsTr("  ·  your price") : "")
                : modelData.cost === "No price" ? qsTr("The price is not known. Add it to see what it cost.") : qsTr("The cost comes from the agent itself.")
            Loader {
                active: price.used
                Layout.fillWidth: true
                sourceComponent: ColumnLayout {
                    spacing: 14
                    GridLayout {
                        columns: root.width > 900 ? 5 : 3
                        columnSpacing: 10
                        rowSpacing: 10
                        Layout.fillWidth: true
                        Repeater {
                            id: fields
                            model: root.app.columns
                            ColumnLayout {
                                required property string modelData
                                required property int index
                                property alias value: field.text
                                spacing: 4
                                Caption { text: root.labels[modelData]; wrapMode: Text.NoWrap }
                                TextField { id: field; text: price.known ? price.modelData.rates[index] : ""; Layout.fillWidth: true; Accessible.name: root.labels[modelData] }
                            }
                        }
                    }
                    RowLayout {
                        spacing: 8
                        Button { text: qsTr("Save price"); onClicked: root.app.setPrice(price.modelData.name, root.app.columns.map((c, i) => fields.itemAt(i).value)) }
                        Button { visible: price.modelData.own; text: qsTr("Use the built-in price"); onClicked: root.app.setPrice(price.modelData.name, []) }
                    }
                }
            }
        }
    }
}
