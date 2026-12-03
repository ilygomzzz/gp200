import QtQuick
import QtQuick.Controls

// The fretboard: 6 strings x frets 0..24, player's view (nut left, low E bottom). Inputs are properties (spec 007): targets [{s,f,kind}],
// heat, zone, activeString; feedback lives on the dots (kind dot = asked, found = right: pop + check, ring = wrong: error glyph, fades).
Rectangle {
    id: neck
    property var targets: []
    property var heat: []
    property int zone: 12
    property int activeString: 0
    property bool canPractice: true
    signal info(int s, int f)
    signal practice(int s, int f)
    signal resetPos(int s, int f)
    readonly property int lab: 32
    readonly property int ytop: 24
    readonly property int minW: lab + T.open_w + 24 * T.fret_min
    readonly property real cw: Math.max(fl.width, minW)
    readonly property real fw: (cw - lab - T.open_w) / 24
    function cx(f) { return f === 0 ? lab + T.open_w / 2 : lab + T.open_w + (f - 0.5) * fw }
    function mixc(a, b, t) { var x = Qt.color(a), y = Qt.color(b); return Qt.rgba(x.r + (y.r - x.r) * t, x.g + (y.g - x.g) * t, x.b + (y.b - x.b) * t, 1) }
    readonly property var heatMap: { var m = {}; var h = neck.heat; for (var i = 0; i < h.length; i++) m[h[i].s + ":" + h[i].f] = h[i]; return m }
    readonly property var targetMap: { var m = {}; var h = neck.targets; for (var i = 0; i < h.length; i++) m[h[i].s + ":" + h[i].f] = h[i].kind; return m }
    property real gap: T.string_gap  // string spacing; the page may grow it
    readonly property real fixedH: ytop + 2 * T.s3 + 8
    implicitHeight: fixedH + 6 * gap
    radius: T.r_plate; color: T.plate; border.color: T.plate_border

    Flickable {
        id: fl
        anchors { fill: parent; margins: T.s3 }
        contentWidth: neck.cw; contentHeight: height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.horizontal: ScrollBar { visible: neck.cw > fl.width }
        Item {
            width: neck.cw; height: fl.height
            Rectangle {  // wood
                x: neck.lab; y: neck.ytop; width: neck.cw - neck.lab; height: 6 * neck.gap
                color: T.neck_wood; border.color: T.neck_wood_hi; radius: 3
            }
            Repeater {  // fret numbers
                model: 25
                Text {
                    required property int index
                    x: neck.cx(index) - width / 2; y: 2
                    text: index; color: T.dim; font.pixelSize: T.font_small; font.family: T.font
                    opacity: index > neck.zone ? T.neck_out_op : 1
                }
            }
            Repeater {  // fret wires + nut
                model: 25
                Rectangle {
                    required property int index
                    x: neck.lab + T.open_w + index * neck.fw - width / 2; y: neck.ytop; height: 6 * neck.gap
                    width: index === 0 ? 5 : 2; color: T.metal
                    opacity: index > neck.zone ? T.neck_out_op : 1
                }
            }
            Repeater {  // inlays
                model: [3, 5, 7, 9, 12, 15, 17, 19, 21, 24]
                Item {
                    required property int modelData
                    readonly property bool dbl: modelData === 12 || modelData === 24
                    opacity: modelData > neck.zone ? T.neck_out_op : 1
                    Repeater {
                        model: parent.dbl ? [2, 4] : [3]
                        Rectangle {
                            required property int modelData
                            width: 12; height: 12; radius: 6; color: T.inlay; opacity: 0.8
                            x: neck.cx(parent.modelData) - 6; y: neck.ytop + modelData * neck.gap - 6
                        }
                    }
                }
            }
            Repeater {  // strings (1..3 plain, 4..6 wound) + labels
                model: 6
                Item {
                    required property int index
                    readonly property int s: index + 1
                    readonly property bool act: neck.activeString === s
                    Text {
                        x: 0; width: neck.lab - 8; horizontalAlignment: Text.AlignRight
                        y: neck.ytop + (s - 0.5) * neck.gap - height / 2
                        text: s + "ª"; font.pixelSize: T.font_small; font.family: T.font
                        color: act ? T.accent : T.dim; font.bold: act
                    }
                    Rectangle {
                        x: neck.lab; width: neck.cw - neck.lab; height: act ? 4 : 1 + s * 0.5
                        y: neck.ytop + (s - 0.5) * neck.gap - height / 2
                        color: act ? T.accent : s <= 3 ? T.string_plain : T.metal_dark
                    }
                }
            }
            Rectangle {  // zone dimming
                visible: neck.zone < 24
                x: neck.lab + T.open_w + neck.zone * neck.fw; y: neck.ytop
                width: neck.cw - x; height: 6 * neck.gap; color: T.scrim
            }
            Repeater {  // positions
                id: pos
                model: 150
                Item {
                    id: p
                    required property int index
                    readonly property int s: Math.floor(index / 25) + 1
                    readonly property int f: index % 25
                    readonly property var h: neck.heatMap[s + ":" + f]
                    readonly property string kind: neck.targetMap[s + ":" + f] || ""
                    x: neck.cx(f) - (f === 0 ? T.open_w : neck.fw) / 2; y: neck.ytop + (s - 1) * neck.gap
                    width: f === 0 ? T.open_w : neck.fw; height: neck.gap
                    activeFocusOnTab: s === 1 && f === 0
                    Accessible.role: Accessible.Button; Accessible.name: s + "ª cuerda, traste " + f
                    Keys.onPressed: (e) => {
                        var t = -1
                        if (e.key === Qt.Key_Right && f < 24) t = index + 1
                        else if (e.key === Qt.Key_Left && f > 0) t = index - 1
                        else if (e.key === Qt.Key_Down && s < 6) t = index + 25
                        else if (e.key === Qt.Key_Up && s > 1) t = index - 25
                        if (t >= 0) { pos.itemAt(t).forceActiveFocus(); e.accepted = true }
                        else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { neck.info(s, f); e.accepted = true }
                        else if (e.key === Qt.Key_Menu) { menu.ps = s; menu.pf = f; menu.popup(); e.accepted = true }
                    }
                    Rectangle {  // heat dot / target / ring
                        id: dotv
                        anchors.centerIn: parent
                        width: T.dot; height: T.dot; radius: T.dot / 2
                        visible: p.kind !== "" || !!p.h
                        color: p.kind === "dot" ? T.accent : p.kind === "found" ? T.ok
                               : p.kind === "ring" ? "transparent"
                               : p.h && p.h.n > 0 ? neck.mixc(T.danger, T.ok, p.h.acc) : "transparent"
                        opacity: p.kind === "" && p.h ? 0.35 + 0.65 * Math.min(1, p.h.n / 5) : 1
                        border.width: p.kind === "ring" ? 2 : p.kind === "" && p.h && p.h.n === 0 ? 1 : 0
                        border.color: p.kind === "ring" ? T.danger : T.ink_off
                        SequentialAnimation {  // right: pop 1 -> 1.25 -> 1
                            id: pop
                            NumberAnimation { target: dotv; property: "scale"; to: 1.25; duration: T.dur_m / 2 }
                            NumberAnimation { target: dotv; property: "scale"; to: 1; duration: T.dur_m / 2 }
                        }
                        NumberAnimation { id: fade; target: dotv; property: "opacity"; from: 1; to: 0.4; duration: T.dur_l }  // wrong: fade to 0.4
                        Connections {
                            target: p
                            function onKindChanged() {
                                if (!T.motion) return
                                if (p.kind === "found") pop.restart()
                                else if (p.kind === "ring") fade.restart()
                            }
                        }
                        Text {
                            anchors.centerIn: parent
                            visible: p.kind === "found" || p.kind === "ring" || (p.kind === "" && !!p.h && p.h.n > 0)
                            text: p.kind === "found" ? T.glyphs.ok : p.kind === "ring" ? T.glyphs.error : p.h ? Math.round(p.h.acc * 100) : ""
                            font.family: p.kind === "found" || p.kind === "ring" ? T.icon_font : T.font; font.pixelSize: T.font_small
                            color: p.kind === "found" ? T.ink_dark : p.kind === "ring" ? T.danger : T.text
                        }
                    }
                    Rectangle {
                        anchors.centerIn: parent; width: T.dot + 6; height: width; radius: width / 2
                        color: "transparent"; border.width: 2; border.color: T.accent; visible: p.activeFocus
                    }
                    MouseArea {
                        anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: (m) => {
                            p.forceActiveFocus()
                            if (m.button === Qt.RightButton) { menu.ps = p.s; menu.pf = p.f; menu.popup() }
                            else neck.info(p.s, p.f)
                        }
                    }
                }
            }
        }
    }
    Menu {
        id: menu
        property int ps: 1
        property int pf: 0
        MenuItem { text: "Practicar esta posición"; enabled: neck.canPractice; onTriggered: neck.practice(menu.ps, menu.pf) }
        MenuItem { text: "Borrar su progreso"; onTriggered: neck.resetPos(menu.ps, menu.pf) }
    }
}
