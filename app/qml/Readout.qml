import QtQuick
import QtQuick.Layouts

// Live pitch readout (also the future tuner strip): note, cents, strip, Hz; "Sin audio" + Reintentar when the source fails.
Rectangle {
    id: ro
    implicitHeight: 56
    radius: T.r_plate; color: T.plate; border.color: T.plate_border
    readonly property var r: trainer.readout
    readonly property bool voiced: r.name !== undefined
    readonly property bool err: trainer.audio === "error"
    RowLayout {
        anchors { fill: parent; leftMargin: T.s4; rightMargin: T.s4 }
        spacing: T.s4
        Text { visible: !ro.err; text: "Suena"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        Text {
            visible: !ro.err && !ro.voiced; text: "Toca una nota"; color: T.dim; font.pixelSize: T.font_display; font.family: T.font
        }
        Text {
            visible: ro.err; text: "Sin audio"; color: T.dim; font.pixelSize: T.font_display; font.family: T.font
        }
        Btn { visible: ro.err; text: "Reintentar"; onClicked: trainer.retry() }
        Text {
            visible: ro.voiced && !ro.err
            text: (ro.voiced ? ro.r.name + " " + ro.r.octave : "")
            color: T.text; font.pixelSize: T.font_display; font.family: T.font; font.bold: true
        }
        Text {
            visible: ro.voiced && !ro.err
            text: ro.voiced ? (ro.r.cents > 0 ? "+" : "") + ro.r.cents + " c" : ""
            color: ro.voiced && Math.abs(ro.r.cents) <= 5 ? T.ok : T.dim; font.pixelSize: T.font_body; font.family: T.font
        }
        Rectangle {
            visible: ro.voiced && !ro.err
            Layout.preferredWidth: 220; Layout.preferredHeight: 8; radius: 4; color: T.field_bg; border.color: T.field_border
            Rectangle { x: parent.width * 0.45; width: parent.width * 0.1; height: parent.height; color: T.meter_lo; opacity: 0.5 }
            Rectangle {
                width: 4; height: 16; radius: 2; y: -4; color: T.text
                x: ro.voiced ? parent.width * (0.5 + Math.max(-50, Math.min(50, ro.r.cents)) / 100) - 2 : 0
            }
        }
        Text {
            visible: ro.voiced && !ro.err
            text: ro.voiced ? Number(ro.r.hz).toLocaleString(Qt.locale("es_ES"), "f", 1) + " Hz" : ""
            color: T.dim; font.pixelSize: T.font_small; font.family: T.font
        }
        Text {
            visible: ro.voiced && !ro.err; text: ro.voiced ? ro.r.letter : ""; color: T.dim; font.pixelSize: T.font_small; font.family: T.font
        }
        Item { Layout.fillWidth: true }
    }
}
