import QtQuick

// 12 keys of the chromatic octave (spec 007 B): white keys are one cell, black keys two clickable halves ("Do#" | "Reb") that fix the spelling.
Row {
    id: kp
    property int root: 9
    property bool flat: false
    property bool locked: false
    signal picked(int pc, bool flat)
    spacing: 2
    Repeater {
        model: scalesView.keyRows
        Row {
            required property var modelData
            spacing: 1
            Repeater {
                model: modelData
                Rectangle {
                    required property var modelData
                    readonly property bool sel: kp.root === modelData.pc && (modelData.pc !== 1 && modelData.pc !== 3 && modelData.pc !== 6 && modelData.pc !== 8 && modelData.pc !== 10 || kp.flat === modelData.flat)
                    readonly property bool black: [1, 3, 6, 8, 10].indexOf(modelData.pc) >= 0
                    width: black ? 36 : 44; height: 32; radius: T.r_card
                    color: sel ? T.accent : black ? T.field_bg : T.plate; border.color: T.plate_border
                    opacity: kp.locked ? 0.5 : 1
                    activeFocusOnTab: !kp.locked
                    border.width: activeFocus ? 2 : 1
                    Accessible.role: Accessible.RadioButton; Accessible.name: modelData.label
                    Keys.onPressed: (e) => { if (e.key === Qt.Key_Space || e.key === Qt.Key_Return) { kp.picked(modelData.pc, modelData.flat); e.accepted = true } }
                    Text { anchors.centerIn: parent; text: modelData.label; font.pixelSize: T.font_small; font.family: T.font; color: sel ? T.accent_text : T.text }
                    MouseArea { anchors.fill: parent; enabled: !kp.locked; onClicked: kp.picked(modelData.pc, modelData.flat) }
                }
            }
        }
    }
}
