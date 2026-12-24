pragma Singleton
import QtQuick

// Dark only. The accent is the one chosen in Windows Settings.
QtObject {
    readonly property SystemPalette system: SystemPalette {}
    readonly property color accent: system.accent
    readonly property color base: "#151517"
    readonly property color text: "#ffffff"
    readonly property color muted: "#b4b4ba"
    readonly property color card: "#1e1e21"
    readonly property color raised: "#26262a"
    readonly property color cardLine: "#2b2b30"
    readonly property color line: "#303036"
    readonly property color hover: "#0fffffff"
    readonly property color pressed: "#08ffffff"
    readonly property color good: "#6ccb5f"
    readonly property color warn: "#fce100"
    readonly property color bad: "#ff99a4"
    readonly property color levelText: "#000000"
    readonly property string display: "Segoe UI Variable Display"

    function level(name) { return name === "good" ? good : name === "warn" ? warn : bad }
    function levelBack(name) { return name === "good" ? "#24301c" : name === "warn" ? "#3a2f17" : "#3d2426" }
}
