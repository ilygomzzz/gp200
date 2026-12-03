import QtQuick
import QtQuick.Controls
import QtQuick.Shapes

// One station of the lesson map: round plate, block glyph (lock when "Pronto"), progress ring, name, % or "Pronto".
Item {
    id: node
    property string lesson: ""
    property string title: ""
    property int pct: 0
    property bool open: false
    property bool compact: false
    readonly property int d: compact ? T.map_node_c : T.map_node
    signal activated()
    width: d; height: d + 2 * T.s6
    activeFocusOnTab: true
    opacity: open ? 1 : T.ghost_op
    Accessible.role: Accessible.Button; Accessible.name: title + ", " + (open ? pct + " %" : "pronto")
    Keys.onPressed: (e) => { if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter || e.key === Qt.Key_Space) { if (open) node.activated(); e.accepted = true } }
    Rectangle {
        id: disc
        width: node.d; height: node.d; radius: node.d / 2
        color: node.activeFocus || ma.containsMouse ? T.sel_fill : T.plate
        border.width: node.activeFocus ? 2 : 1; border.color: node.activeFocus ? T.accent : T.plate_border
        Shape {
            ShapePath {
                strokeColor: T.ink_off; strokeWidth: T.map_ring; fillColor: "transparent"
                PathAngleArc { centerX: node.d / 2; centerY: node.d / 2; radiusX: node.d / 2 - T.map_ring / 2; radiusY: node.d / 2 - T.map_ring / 2; startAngle: 0; sweepAngle: 360 }
            }
            ShapePath {
                strokeColor: T.ok; strokeWidth: T.map_ring; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                PathAngleArc {
                    centerX: node.d / 2; centerY: node.d / 2; radiusX: node.d / 2 - T.map_ring / 2; radiusY: node.d / 2 - T.map_ring / 2
                    startAngle: -90; sweepAngle: node.open ? 3.6 * Math.min(100, node.pct) : 0
                }
            }
        }
        Text {
            anchors.centerIn: parent; text: node.open ? T.glyphs[node.lesson] : T.glyphs.lock
            font.family: T.icon_font; font.pixelSize: T.font_title * 2; color: T.text
        }
    }
    Text {
        y: node.d + T.s2; width: node.d; horizontalAlignment: Text.AlignHCenter
        text: node.title; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true
    }
    Text {
        y: node.d + T.s2 + T.s5; width: node.d; horizontalAlignment: Text.AlignHCenter
        text: node.open ? node.pct + " %" : "Pronto"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font
    }
    MouseArea {
        id: ma
        anchors.fill: disc; hoverEnabled: true; cursorShape: node.open ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: { node.forceActiveFocus(); if (node.open) node.activated() }
    }
    Tip { text: "Pronto"; visible: !node.open && (ma.containsMouse || node.activeFocus) }
}
