import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

// Terms of use and privacy policy. Shown before anything else until they are accepted, and from Settings.
ColumnLayout {
    id: root
    required property var app
    property bool reading: false
    property string which: "privacy"
    property string language: Qt.locale().name.startsWith("az") ? "az" : "en"
    readonly property var words: language === "az"
        ? { terms: "İstifadə şərtləri", privacy: "Məxfilik siyasəti", agree: "Şərtləri və məxfilik siyasətini oxudum, razıyam", accept: "Davam et", leave: "Çıx", back: "Geri" }
        : { terms: "Terms of use", privacy: "Privacy policy", agree: "I have read the terms and the privacy policy and agree", accept: "Continue", leave: "Quit", back: "Back" }
    signal closed()
    spacing: 0

    RowLayout {
        Layout.margins: 16
        Layout.leftMargin: 32
        Layout.rightMargin: 32
        spacing: 8
        Image { source: "icons/app.svg"; sourceSize: Qt.size(28, 28); Layout.rightMargin: 6 }
        TabBar {
            TabButton { text: root.words.privacy; width: implicitWidth; checked: root.which === "privacy"; onClicked: root.which = "privacy" }
            TabButton { text: root.words.terms; width: implicitWidth; checked: root.which === "terms"; onClicked: root.which = "terms" }
            currentIndex: root.which === "privacy" ? 0 : 1
        }
        Item { Layout.fillWidth: true }
        ComboBox {
            model: ["Azərbaycanca", "English"]
            currentIndex: root.language === "az" ? 0 : 1
            implicitWidth: 150
            Accessible.name: "Dil, Language"
            onActivated: root.language = currentIndex === 0 ? "az" : "en"
        }
    }
    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
    Page {
        id: page
        columnWidth: 720
        Layout.fillWidth: true
        Layout.fillHeight: true
        Repeater {
            model: root.app.legal(root.which, root.language)  // one entry per paragraph, list or heading
            onModelChanged: if (page.contentItem) page.contentItem.contentY = 0
            Body {
                required property string modelData
                readonly property bool heading: modelData.startsWith("#")
                Layout.fillWidth: true
                Layout.topMargin: modelData.startsWith("## ") ? 16 : 0
                Layout.bottomMargin: 4
                textFormat: heading ? Text.PlainText : Text.MarkdownText
                text: heading ? modelData.replace(/^#+ /, "") : modelData
                font.pixelSize: modelData.startsWith("## ") ? 18 : heading ? 28 : 14
                font.weight: heading ? Font.DemiBold : Font.Normal
                Accessible.role: heading ? Accessible.Heading : Accessible.StaticText
            }
        }
    }
    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.line }
    RowLayout {
        Layout.margins: 16
        Layout.leftMargin: 32
        Layout.rightMargin: 32
        spacing: 8
        CheckBox { id: agree; visible: !root.reading; text: root.words.agree; leftPadding: 0 }
        Item { Layout.fillWidth: true }
        Button { visible: root.reading; text: root.words.back; onClicked: root.closed() }
        Button { visible: !root.reading; text: root.words.leave; onClicked: Qt.quit() }
        Button { visible: !root.reading; text: root.words.accept; highlighted: true; enabled: agree.checked; onClicked: Qt.callLater(root.app.acceptTerms) }
    }
}
