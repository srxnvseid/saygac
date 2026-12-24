import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

ApplicationWindow {
    id: window
    required property var app
    property int page: 0
    property string task: ""
    property string reading: ""
    readonly property bool showLegal: reading !== "" || !app.termsAccepted
    readonly property int navWidth: width < 900 ? 180 : 220

    width: 1080
    height: 760
    minimumWidth: 800
    minimumHeight: 560
    title: app.demo ? qsTr("Saygac (demo with made-up data)") : "Saygac"
    color: Theme.base
    function startTask() { if (!showLegal && !app.running) start.open() }
    onPageChanged: { task = ""; message.open = false }

    Connections {
        target: window.app
        function onSaid(level, text) { message.level = level; message.text = text; message.open = true; hide.restart() }
    }

    component NavItem: ItemDelegate {
        id: nav
        property string glyph
        property int index
        readonly property bool current: window.page === index
        Layout.fillWidth: true
        implicitHeight: 38
        leftPadding: 14
        onClicked: { window.page = index; window.task = "" }
        Accessible.name: text
        Accessible.role: Accessible.PageTab
        background: Rectangle {
            radius: 5
            color: nav.down ? Theme.pressed : nav.current || nav.hovered ? Theme.hover : "transparent"
            border.width: nav.visualFocus ? 2 : 0
            border.color: Theme.text
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 3
                height: nav.current ? 16 : 0
                radius: 1.5
                color: Theme.accent
                Behavior on height { NumberAnimation { duration: 167; easing.type: Easing.OutCubic } }
            }
        }
        contentItem: RowLayout {
            spacing: 14
            Icon { name: nav.glyph; size: 16; Layout.preferredWidth: 16 }
            Body { text: nav.text; Layout.fillWidth: true; wrapMode: Text.NoWrap }
        }
    }

    Loader {
        anchors.fill: parent
        active: window.showLegal
        sourceComponent: Legal { app: window.app; reading: window.app.termsAccepted; which: window.reading || "privacy"; onClosed: window.reading = "" }
    }

    RowLayout {
        visible: !window.showLegal
        anchors.fill: parent
        spacing: 0
        ColumnLayout {
            Layout.fillHeight: true
            Layout.preferredWidth: window.navWidth
            Layout.maximumWidth: window.navWidth
            Layout.margins: 8
            spacing: 4
            RowLayout {
                spacing: 12
                Layout.margins: 8
                Layout.bottomMargin: 14
                Image { source: "icons/app.svg"; sourceSize: Qt.size(32, 32) }
                Body { text: "Saygac"; font.weight: Font.DemiBold; font.pixelSize: 16; Layout.fillWidth: true }
            }
            NavItem { index: 0; glyph: "home"; text: qsTr("Home") }
            NavItem { index: 1; glyph: "tasks"; text: qsTr("Tasks") }
            NavItem { index: 2; glyph: "sessions"; text: qsTr("Sessions") }
            NavItem { index: 3; glyph: "agents"; text: qsTr("Agents") }
            Item { Layout.fillHeight: true }
            Button { visible: window.app.updates.announce; text: qsTr("Version %1 is ready").arg(window.app.updates.newest); Layout.fillWidth: true; Layout.bottomMargin: 6; onClicked: window.page = 4 }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line; Layout.bottomMargin: 4 }
            NavItem { index: 4; glyph: "settings"; text: qsTr("Settings") }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            InfoBar {
                id: message
                visible: open
                onClosed: open = false
                Layout.fillWidth: true
                Layout.leftMargin: 32
                Layout.rightMargin: 32
                Layout.topMargin: 12
                Layout.maximumWidth: 1000
                Timer { id: hide; interval: message.level === "good" ? 6000 : 20000; onTriggered: message.open = false }
            }
            StackLayout {
                currentIndex: window.task ? 5 : window.page
                Home { app: window.app; onOpenTask: key => window.task = key; onStartTask: start.open() }
                Tasks { app: window.app; onOpenTask: key => window.task = key; onStartTask: start.open() }
                Sessions { app: window.app; onOpenTask: key => window.task = key }
                Agents { app: window.app }
                Settings { app: window.app; onRead: which => window.reading = which }
                Task { app: window.app; key: window.task; onClosed: window.task = ""; onGo: key => window.task = key }
            }
        }
    }
    StartDialog { id: start; app: window.app }

    Repeater {
        model: 5
        Item { required property int index; Shortcut { sequence: "Ctrl+" + (index + 1); enabled: !window.showLegal; onActivated: { window.page = index; window.task = "" } } }
    }
    Shortcut { sequence: "Esc"; enabled: window.task !== ""; onActivated: window.task = "" }
    Shortcut { sequence: "Ctrl+N"; enabled: !window.showLegal && !window.app.running; onActivated: start.open() }
}
