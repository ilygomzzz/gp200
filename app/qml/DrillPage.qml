import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// One page for every app/drills.py lesson (specs 008, 009): strip (exercise, options, tempo), card + tuner dial, neck, timing lane.
Flickable {
    id: fl
    readonly property var v: drill.v
    readonly property bool run: v.running === true
    readonly property bool noAudio: trainer.audio === "error"
    contentWidth: width; contentHeight: col.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { }
    ColumnLayout {
        id: col
        width: fl.width; spacing: T.s3
        Flow {
            id: strip
            Layout.fillWidth: true; spacing: T.s3
            Row {
                spacing: T.s2; height: 32
                Btn { glyph: T.glyphs.back; tip: "Volver al mapa"; onClicked: trainer.back() }
                Text { text: fl.v.name || ""; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true; anchors.verticalCenter: parent.verticalCenter }
            }
            Seg { labels: fl.v.exercises || []; current: (fl.v.exercise || 1) - 1; locked: fl.run; onPicked: (i) => drill.choose(i + 1) }
            Repeater {
                model: fl.v.options || []
                Item {
                    id: op
                    required property var modelData
                    readonly property bool few: modelData.labels.length <= 5
                    width: few ? seg.implicitWidth : 220; height: 32
                    Seg { id: seg; visible: op.few; labels: op.few ? op.modelData.labels : []; current: op.modelData.cur; locked: fl.run; onPicked: (i) => drill.setOption(op.modelData.id, i) }
                    ComboBox {
                        visible: !op.few; anchors.fill: parent; enabled: !fl.run
                        model: op.few ? [] : op.modelData.labels; currentIndex: op.modelData.cur
                        onActivated: (i) => drill.setOption(op.modelData.id, i)
                    }
                }
            }
            Row {
                visible: fl.v.click === true; spacing: T.s2; height: 32
                Btn { glyph: "−"; tip: "Menos tempo (-)"; enabled: !fl.run; onClicked: drill.nudgeBpm(-5) }
                Text { text: fl.v.bpm + " BPM"; color: T.text; font.pixelSize: T.font_body; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
                Btn { glyph: "+"; tip: "Más tempo (+)"; enabled: !fl.run; onClicked: drill.nudgeBpm(5) }
                Rectangle {  // beat light, delayed by the calibrated latency
                    width: 16; height: 16; radius: 8; anchors.verticalCenter: parent.verticalCenter
                    color: fl.run && fl.v.lit >= 0 ? (fl.v.lit % 4 === 0 ? T.accent : T.ink_soft) : "transparent"; border.color: T.ink_soft
                }
            }
            Btn {
                visible: !fl.v.reading
                primary: true; text: fl.run ? "Parar" : "Empezar"; enabled: fl.run || !fl.noAudio
                tip: fl.noAudio ? "Sin audio: no se puede comprobar lo que tocas" : ""
                onClicked: drill.toggle()
            }
        }
        RowLayout {
            id: cardRow
            Layout.fillWidth: true; spacing: T.s3
            Rectangle {  // card
                Layout.fillWidth: true; Layout.preferredHeight: 220
                radius: T.r_plate; color: T.plate; border.color: T.plate_border
                ColumnLayout {
                    anchors { fill: parent; margins: T.s4 }
                    spacing: T.s2
                    Text {
                        text: fl.v.calibrating ? "Toca en cada clic" : fl.v.title || ""; Layout.fillWidth: true; elide: Text.ElideRight
                        color: T.text; font.pixelSize: T.font_display; font.family: T.font
                    }
                    Text {
                        visible: text !== ""; Layout.fillWidth: true; elide: Text.ElideRight; color: T.dim; font.pixelSize: T.font_body; font.family: T.font
                        text: fl.v.calibrating ? "Golpes oídos: " + fl.v.heard + ". Se mide el retardo de tu sonido, solo una vez por salida de audio"
                              : !fl.run && fl.v.needsCalibration ? "Primero se calibra el retardo de tu sonido (unos segundos)" : fl.v.sub || ""
                    }
                    Flow {
                        Layout.fillWidth: true; spacing: T.s1; visible: !fl.v.calibrating
                        Repeater {
                            model: fl.v.chips || []
                            Rectangle {
                                required property var modelData
                                width: Math.max(28, chip.implicitWidth + T.s3); height: 28; radius: T.r_pill
                                color: modelData.on ? T.accent : T.field_bg; border.color: T.plate_border
                                Text { id: chip; anchors.centerIn: parent; text: modelData.text; font.pixelSize: T.font_small; font.family: T.font; color: modelData.on ? T.accent_text : T.text }
                            }
                        }
                    }
                    Text {
                        visible: text !== ""; text: fl.v.body || ""; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 5; elide: Text.ElideRight
                        color: T.text; font.pixelSize: T.font_body; font.family: T.font
                    }
                    Flow {
                        Layout.fillWidth: true; spacing: T.s2
                        Repeater {
                            model: fl.v.choices || []
                            Btn { required property int index; required property string modelData; text: modelData; onClicked: drill.answer(index) }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Text {
                        readonly property var fb: fl.v.fb || ({})
                        visible: fl.run && !!fb.text && fb.text !== fl.v.title; Layout.fillWidth: true; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
                        text: fb.text || ""; color: fb.kind === "ok" ? T.ok : fb.kind === "wrong" ? T.danger : T.dim; font.pixelSize: T.font_body; font.family: T.font
                    }
                    RowLayout {
                        Layout.fillWidth: true; spacing: T.s4
                        Repeater { model: fl.run ? [] : (fl.v.summary || []); Text { required property string modelData; text: modelData; color: T.text; font.pixelSize: T.font_body; font.family: T.font } }
                        Text { visible: text !== ""; text: fl.v.step || ""; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
                        Text { visible: text !== ""; text: fl.v.note || ""; color: T.warn; font.pixelSize: T.font_body; font.family: T.font }
                        Text { visible: text !== ""; text: fl.v.error || ""; color: T.danger; font.pixelSize: T.font_small; font.family: T.font }
                        Item { Layout.fillWidth: true }
                        Repeater { model: fl.v.actions || []; Btn { required property var modelData; text: modelData.label; onClicked: drill.act(modelData.id) } }
                        Btn { visible: fl.v.canSkip === true; enabled: !fl.v.wait; text: "Saltar"; tip: "Espacio"; onClicked: drill.skip() }
                    }
                }
            }
            Readout { compact: fl.width < T.w_medium; Layout.preferredWidth: implicitWidth; Layout.preferredHeight: implicitHeight; Layout.alignment: Qt.AlignTop }
        }
        GoalDial { id: dial; visible: fl.v.id === "tech" && fl.v.exercise <= 2; Layout.fillWidth: true }
        TimingLane { id: lane; visible: fl.v.hasLane === true; items: fl.v.lane || []; Layout.fillWidth: true }
        Neck {
            // takes the height the rest leaves (strings 0.7x to 1.5x apart), so nothing needs scrolling with the guitar in hand
            readonly property real extra: (dial.visible ? dial.implicitHeight + T.s3 : 0) + (lane.visible ? lane.implicitHeight + T.s3 : 0)
            gap: Math.max(T.string_gap * 0.7, Math.min(T.string_gap * 1.5, (fl.height - strip.height - cardRow.height - extra - help.implicitHeight - 3 * T.s3 - fixedH) / 6))
            Layout.fillWidth: true; Layout.preferredHeight: implicitHeight
            scalesMode: true; canPractice: false
            marks: drill.marks; targets: drill.targets; zone: 24
        }
        Text { id: help; text: fl.v.help || ""; color: T.dim; font.pixelSize: T.font_small; font.family: T.font; Layout.fillWidth: true; wrapMode: Text.WordWrap }
    }
}
