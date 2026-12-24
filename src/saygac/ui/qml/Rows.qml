import QtQuick

// A Repeater that keeps its rows when only the numbers in them change. A new list as model would build every row again,
// and a click, a tooltip or the keyboard focus on one of them would be lost. Rows read their data with at(index).
Repeater {
    id: root
    property var rows: []
    property var shown: []  // never shorter than the rows on screen, so a row on its way out still has its data
    function at(i) { return shown[i] }
    model: 0
    onRowsChanged: { shown = [...rows, ...shown.slice(rows.length)]; model = rows.length }
}
