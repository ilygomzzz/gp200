import QtQuick

// Bend / vibrato (spec 008 C): how far the note is from its unbent pitch, live. Green band = the target +-20 cents; without a target only the swing shows.
Rectangle {
    id: g
    readonly property var v: drill.goal
    readonly property bool bend: (v.target || 0) > 0
    readonly property real lo: bend ? -50 : -100
    readonly property real hi: bend ? v.target + 100 : 100
    function px(c) { return T.s4 + (width - 2 * T.s4) * (Math.max(lo, Math.min(hi, c)) - lo) / (hi - lo) }
    implicitHeight: 56
    radius: T.r_card; color: T.plate; border.color: T.plate_border
    Accessible.name: "Afinación: " + (v.cents || 0) + " cents"
    Rectangle { visible: g.bend; x: g.px(g.v.target - 20); width: g.px(g.v.target + 20) - x; y: T.s1; height: parent.height - 2 * T.s1; radius: T.s1; color: T.ok; opacity: 0.35 }
    Rectangle { x: g.px(0) - 1; width: 2; y: T.s2; height: parent.height - 2 * T.s2; color: T.ink_soft }
    Rectangle { x: g.px(g.v.cents || 0) - 3; width: 6; y: T.s2; height: parent.height - 2 * T.s2; radius: 3; color: T.accent }
    Text { x: g.px(0) + T.s2; anchors.verticalCenter: parent.verticalCenter; text: "nota"; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
    Text { visible: g.bend; x: g.px(g.v.target + 20) + T.s1; anchors.verticalCenter: parent.verticalCenter; text: "destino"; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
}
