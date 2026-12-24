import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "."

Page {
    id: root
    required property var app
    readonly property var up: app.updates
    signal read(string which)
    title: qsTr("Settings")

    Card {
        icon: "money"
        title: qsTr("Monthly budget")
        detail: qsTr("In US dollars at API prices. Saygac tells you at 80% and at 100%. Leave it empty for no budget.")
        TextField { id: budget; text: root.app.budget > 0 ? root.app.budget : ""; placeholderText: qsTr("None"); Layout.preferredWidth: 110; Accessible.name: qsTr("Monthly budget in US dollars"); onAccepted: save.clicked() }
        Button { id: save; text: qsTr("Save"); onClicked: if (root.app.setBudget(budget.text)) root.app.said("good", qsTr("The budget is saved.")) }
    }
    Card {
        visible: root.app.canAutostart
        icon: "power"
        title: qsTr("Start with Windows")
        detail: qsTr("Opens next to the clock and logs while you work. Without it, Saygac catches up when you open it.")
        Switch { checked: root.app.autostart; rightPadding: 0; Accessible.name: qsTr("Start with Windows"); onToggled: root.app.setAutostart(checked) }
    }

    Group { text: qsTr("Your data") }
    Card {
        icon: "save"
        title: qsTr("Export everything")
        detail: qsTr("A CSV file with every response, its task and its cost. Opens in Excel.")
        Button { text: qsTr("Export"); onClicked: file.open() }
        FileDialog { id: file; fileMode: FileDialog.SaveFile; defaultSuffix: "csv"; nameFilters: ["CSV (*.csv)"]; onAccepted: root.app.export(selectedFile) }
    }
    Card { icon: "folder"; title: qsTr("Where the log is"); detail: root.app.folder; path: true; Button { text: qsTr("Open folder"); enabled: !root.app.demo; onClicked: root.app.openFolder() } }

    Group { text: qsTr("Updates") }
    Card {
        icon: "update"
        title: qsTr("Saygac %1").arg(root.app.version)
        detail: root.app.demo ? qsTr("The demo does not connect to anything.") : root.up.busy === "check" ? qsTr("Looking for a new version") : root.up.busy === "download" ? qsTr("Downloading, %1%").arg(root.up.percent) : root.up.text || qsTr("Not checked yet")
        Button { visible: root.up.newest !== ""; flat: true; text: qsTr("What is new"); onClicked: root.app.showReleases() }
        Button {
            text: root.up.newest === "" ? qsTr("Check now") : root.up.canInstall ? qsTr("Update and restart") : qsTr("Download")
            highlighted: root.up.newest !== ""
            enabled: !root.up.busy && !root.app.demo
            onClicked: root.up.newest === "" ? root.app.checkUpdates() : root.up.canInstall ? root.app.installVersion(root.up.newest) : root.app.showReleases()
        }
    }
    Card {
        visible: root.up.canInstall
        icon: "sync"
        title: qsTr("Look for updates automatically")
        detail: qsTr("Asks GitHub when Saygac starts and once a day. Nothing is installed until you choose it.")
        Switch { checked: root.up.check; rightPadding: 0; Accessible.name: qsTr("Look for updates automatically"); onToggled: root.app.setUpdateCheck(checked) }
    }
    Card {
        visible: root.up.canInstall
        enabled: root.up.check
        icon: "save"
        title: qsTr("Download updates automatically")
        detail: qsTr("Gets a new version in the background, about 35 MB, so that only the restart is left.")
        Switch { checked: root.up.auto; rightPadding: 0; Accessible.name: qsTr("Download updates automatically"); onToggled: root.app.setAutoDownload(checked) }
    }
    Expander {
        visible: root.up.canInstall
        icon: "restore"
        title: qsTr("Go back to an earlier version")
        detail: qsTr("If a new version does not work for you. Your log and settings stay.")
        Body { visible: root.up.earlier.length === 0; color: Theme.muted; text: root.up.text ? qsTr("There is no earlier version.") : qsTr("Choose “Check now” above to see the earlier versions."); Layout.fillWidth: true }
        Repeater {
            model: root.up.earlier
            RowLayout {
                id: earlier
                required property var modelData
                Body { text: qsTr("Version %1").arg(earlier.modelData.version) }
                Caption { text: earlier.modelData.date; Layout.fillWidth: true; Layout.leftMargin: 8 }
                Button { text: qsTr("Install and restart"); Accessible.name: qsTr("Install version %1 and restart").arg(earlier.modelData.version); enabled: !root.up.busy; onClicked: root.app.installVersion(earlier.modelData.version) }
            }
        }
    }

    Group { text: qsTr("About") }
    Card {
        icon: "lock"
        title: qsTr("Terms and privacy")
        detail: qsTr("Saygac collects nothing. Free and open source under the MIT licence.")
        Button { text: qsTr("Terms of use"); onClicked: root.read("terms") }
        Button { text: qsTr("Privacy policy"); onClicked: root.read("privacy") }
    }
    Card {
        icon: "person"
        title: qsTr("Developer")
        detail: qsTr("Said Sarukhanov, srxnvseid on GitHub")
        Button { text: qsTr("Open GitHub"); Accessible.name: qsTr("Open the developer's GitHub page"); onClicked: Qt.openUrlExternally("https://github.com/srxnvseid") }
    }
}
