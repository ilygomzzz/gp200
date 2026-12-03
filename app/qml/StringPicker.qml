import QtQuick

// Which strings to practise: six toggles 6..1 (low E first); at least one stays on.
Row {
    id: sp
    property bool locked: false
    property int chip: 40
    spacing: T.s1
    opacity: locked ? 0.5 : 1
    Repeater {
        model: [6, 5, 4, 3, 2, 1]
        Rectangle {
            required property int modelData
            readonly property bool on: trainer.strings.indexOf(modelData) >= 0
            width: sp.chip; height: 32; radius: T.r_pill
            color: on ? T.accent : T.plate
            border.width: activeFocus ? 2 : 1; border.color: activeFocus ? T.accent : T.plate_border
            activeFocusOnTab: !sp.locked
            Accessible.role: Accessible.CheckBox; Accessible.checkable: true; Accessible.checked: on
            Accessible.name: "Cuerda " + modelData
            Keys.onPressed: (e) => { if (e.key === Qt.Key_Space) { trainer.toggleString(modelData); e.accepted = true } }
            Text {
                anchors.centerIn: parent; text: modelData + "ª"
                color: parent.on ? T.accent_text : T.dim; font.pixelSize: T.font_body; font.family: T.font; font.bold: parent.on
            }
            MouseArea { anchors.fill: parent; enabled: !sp.locked; onClicked: trainer.toggleString(modelData) }
        }
    }
}
