import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

// Tuner dial (spec 007): needle over a +-50 c arc (1.2 deg per cent), big note, Hz + cents. `trainer.readout` is already stabilised
// by audio.ReadoutFilter. Silence = needle parked and dim; held = ring round the note; no audio = "Sin audio" + Reintentar.
Rectangle {
    id: ro
    property bool compact: false
    readonly property real k: compact ? 0.75 : 1
    readonly property var r: trainer.readout
    readonly property bool voiced: r.name !== undefined
    readonly property bool err: trainer.audio === "error"
    readonly property bool inTune: voiced && Math.abs(r.cents) <= T.in_tune_c
    readonly property real px: width / 2
    readonly property real py: 120 * k
    readonly property real rad: 92 * k
    implicitWidth: compact ? T.tuner_w_c : T.tuner_w; implicitHeight: compact ? T.tuner_h_c : T.tuner_h
    radius: T.r_plate; color: T.plate; border.color: T.plate_border
    Accessible.name: err ? "Afinador: sin audio" : voiced ? "Afinador: " + r.name + " " + r.octave + ", " + r.cents + " céntimos" : "Afinador: silencio"

    Shape {  // in-tune zone (+-in_tune_c)
        visible: !ro.err
        ShapePath {
            strokeColor: T.meter_lo; strokeWidth: 10 * ro.k; fillColor: "transparent"; capStyle: ShapePath.FlatCap
            PathAngleArc {
                centerX: ro.px; centerY: ro.py; radiusX: ro.rad - 5 * ro.k; radiusY: ro.rad - 5 * ro.k
                startAngle: -90 - T.in_tune_c * 1.2; sweepAngle: 2 * T.in_tune_c * 1.2
            }
        }
        opacity: 0.5
    }
    Repeater {  // ticks every 10 c
        model: 11
        Rectangle {
            required property int index
            readonly property bool mid: index === 5
            width: 2; height: (mid ? 16 : 10) * ro.k; radius: 1
            color: ro.err ? T.ink_off : mid ? T.text : T.ink_soft
            x: ro.px - 1; y: ro.py - ro.rad
            transform: Rotation { origin.x: 1; origin.y: ro.rad; angle: (index - 5) * 12 }
        }
    }
    Repeater {  // scale labels
        model: [-50, 50]
        Text {
            required property int modelData
            readonly property real a: modelData * 1.2 * Math.PI / 180
            x: ro.px + (ro.rad + 14 * ro.k) * Math.sin(a) - width / 2; y: ro.py - (ro.rad + 14 * ro.k) * Math.cos(a) - height / 2
            visible: ro.k === 1; text: (modelData > 0 ? "+" : "") + modelData
            color: T.dim; font.pixelSize: T.font_small; font.family: T.font; opacity: ro.err ? T.ghost_op : 1
        }
    }
    Rectangle {  // needle
        id: needle
        visible: !ro.err
        width: 2; height: 80 * ro.k; radius: 1
        x: ro.px - 1; y: ro.py - height
        color: ro.err || !ro.voiced ? T.ink_off : ro.inTune ? T.ok : T.text
        transform: Rotation {
            origin.x: 1; origin.y: needle.height
            angle: ro.voiced && !ro.err ? Math.max(-50, Math.min(50, ro.r.cents)) * 1.2 : 0
            Behavior on angle { enabled: T.motion; NumberAnimation { duration: T.dur_s } }
        }
        Behavior on color { enabled: T.motion; ColorAnimation { duration: T.dur_s } }
    }
    Rectangle { visible: !ro.err; x: ro.px - 5; y: ro.py - 5; width: 10; height: 10; radius: 5; color: needle.color }
    Item {  // note
        x: 0; width: ro.width; y: ro.py + T.s3; height: noteText.implicitHeight
        visible: !ro.err
        Rectangle {  // hold ring
            anchors.centerIn: noteText; width: noteText.implicitWidth + 2 * T.s4; height: noteText.implicitHeight; radius: height / 2
            visible: ro.voiced && ro.r.held; color: "transparent"; border.width: 2; border.color: T.accent
        }
        Text {
            id: noteText
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(implicitWidth, ro.width - 4 * T.s4); fontSizeMode: Text.HorizontalFit
            text: ro.voiced ? ro.r.name.split(" / ")[0] + " " + ro.r.octave : "—"  // sharps: the flat spelling is in the line below
            color: ro.voiced ? T.text : T.dim; font.pixelSize: ro.compact ? T.font_title * 2 : T.font_hero; font.family: T.font; font.bold: true
        }
    }
    Text {
        visible: !ro.err
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: T.s2 }
        textFormat: Text.StyledText
        text: !ro.voiced ? "" : ro.r.letter + "   " + Number(ro.r.hz).toLocaleString(Qt.locale("es_ES"), "f", 1) + " Hz   "
              + "<font color='" + (ro.inTune ? T.ok : T.dim) + "'>" + (ro.r.cents > 0 ? "+" : "") + ro.r.cents + " c</font>"
        color: T.dim; font.pixelSize: T.font_body; font.family: T.font
    }
    ColumnLayout {  // no audio
        visible: ro.err
        anchors.centerIn: parent; anchors.verticalCenterOffset: 24 * ro.k; spacing: T.s2
        Text { text: "Sin audio"; color: T.dim; font.pixelSize: T.font_display; font.family: T.font; Layout.alignment: Qt.AlignHCenter }
        Btn { text: "Reintentar"; Layout.alignment: Qt.AlignHCenter; onClicked: trainer.retry() }
    }
}
