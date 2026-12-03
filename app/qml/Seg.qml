import QtQuick

// Segmented pill: `labels`, `current`, signal picked(i); locked = dimmed and inert.
Rectangle {
    id: seg
    property var labels: []
    property int current: 0
    property bool locked: false
    signal picked(int i)
    implicitHeight: 32; implicitWidth: row.implicitWidth
    radius: T.r_pill; color: T.plate; border.color: T.plate_border
    opacity: locked ? 0.5 : 1
    Row {
        id: row
        Repeater {
            model: seg.labels
            Rectangle {
                required property int index
                required property string modelData
                width: Math.max(88, lbl.implicitWidth + 24); height: 32; radius: T.r_pill
                color: seg.current === index ? T.accent : "transparent"
                activeFocusOnTab: !seg.locked
                border.width: activeFocus ? 2 : 0; border.color: T.accent
                Accessible.role: Accessible.RadioButton; Accessible.name: modelData
                Keys.onPressed: (e) => { if (e.key === Qt.Key_Left && index > 0) seg.picked(index - 1); else if (e.key === Qt.Key_Right && index < seg.labels.length - 1) seg.picked(index + 1) }
                Text { id: lbl; anchors.centerIn: parent; text: modelData; font.pixelSize: T.font_body; font.family: T.font; font.bold: seg.current === index; color: seg.current === index ? T.accent_text : T.dim }
                MouseArea { anchors.fill: parent; enabled: !seg.locked; onClicked: seg.picked(index) }
            }
        }
    }
}
