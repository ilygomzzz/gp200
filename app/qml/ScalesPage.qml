import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Escalas page (spec 007 B): strip (key, scale, box, view, exercise, tempo), card + tuner dial, neck with the box marks, timing lane.
Flickable {
    id: fl
    readonly property bool run: scalesView.running
    contentWidth: width; contentHeight: col.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { }
    ColumnLayout {
        id: col
        width: fl.width; spacing: T.s3
        Flow {
            id: rail
            Layout.fillWidth: true; spacing: T.s3
            Row {
                spacing: T.s2; height: 32
                Btn { glyph: T.glyphs.back; tip: "Volver al mapa"; onClicked: trainer.back() }
                Text { text: "Escalas"; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true; anchors.verticalCenter: parent.verticalCenter }
            }
            KeyPicker { root: scalesView.root; flat: scalesView.flat; locked: fl.run; onPicked: (pc, fl_) => scalesView.setKey(pc, fl_) }
            ComboBox {
                id: scaleBox
                width: 220; height: 32; enabled: !fl.run
                model: scalesView.scaleList; textRole: "name"
                currentIndex: { for (var i = 0; i < scalesView.scaleList.length; i++) if (scalesView.scaleList[i].id === scalesView.scale) return i; return 0 }
                onActivated: (i) => scalesView.setScale(scalesView.scaleList[i].id)
            }
            Row {
                spacing: T.s2; height: 32
                Text { text: "Caja"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
                Row {
                    spacing: 2
                    Repeater {
                        model: scalesView.boxMarks
                        Rectangle {
                            required property int index
                            required property var modelData
                            readonly property bool cur: scalesView.box === index + 1
                            width: 32; height: 32; radius: T.r_pill; opacity: fl.run ? 0.5 : 1
                            color: cur ? T.accent : T.plate; border.color: T.plate_border
                            Accessible.role: Accessible.RadioButton; Accessible.name: modelData.tip
                            Text { anchors.centerIn: parent; text: index + 1; font.pixelSize: T.font_body; font.family: T.font; font.bold: parent.cur; color: parent.cur ? T.accent_text : T.dim }
                            Rectangle {  // progress: 0 none, 1 played, 2 clean
                                visible: modelData.mark > 0
                                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: T.s1 }
                                width: 6; height: 6; radius: 3
                                color: modelData.mark > 1 ? T.ok : "transparent"; border.width: 1; border.color: modelData.mark > 1 ? T.ok : T.dim
                            }
                            MouseArea { id: bma; anchors.fill: parent; enabled: !fl.run; hoverEnabled: true; onClicked: scalesView.setBox(index + 1) }
                            ToolTip.visible: bma.containsMouse; ToolTip.text: modelData.tip
                        }
                    }
                }
            }
            Seg { labels: ["Notas", "Grados", "Nada"]; current: ["notes", "degrees", "none"].indexOf(scalesView.view); onPicked: (i) => scalesView.setView(["notes", "degrees", "none"][i]) }
            Seg { labels: ["Arriba y abajo", "Metrónomo", "Grado", "Unir cajas"]; current: scalesView.exercise - 1; locked: fl.run; onPicked: (i) => scalesView.choose(i + 1) }
            Row {
                visible: scalesView.exercise === 2; spacing: T.s2; height: 32
                Btn { glyph: "−"; tip: "Menos tempo (-)"; enabled: !fl.run; onClicked: scalesView.nudgeBpm(-5) }
                Text { text: scalesView.bpm + " BPM"; color: T.text; font.pixelSize: T.font_body; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
                Btn { glyph: "+"; tip: "Más tempo (+)"; enabled: !fl.run; onClicked: scalesView.nudgeBpm(5) }
                Seg { labels: ["Negras", "Corcheas"]; current: scalesView.sub - 1; locked: fl.run; onPicked: (i) => scalesView.setSub(i + 1) }
                Rectangle {  // beat light, delayed by the calibrated latency
                    width: 16; height: 16; radius: 8; anchors.verticalCenter: parent.verticalCenter
                    color: scalesView.lit === 0 ? T.accent : scalesView.lit > 0 ? T.ink_soft : "transparent"; border.color: T.ink_soft
                }
                Btn { text: "Recalibrar"; enabled: !fl.run; onClicked: scalesView.recalibrate() }
            }
            Btn {
                primary: true; text: fl.run ? "Parar" : "Empezar"; enabled: fl.run || !scalesView.noAudio
                tip: scalesView.noAudio ? "Sin audio: no se puede comprobar lo que tocas" : ""
                onClicked: fl.run ? scalesView.stop() : scalesView.start()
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
                    Text { text: scalesView.title; color: T.text; font.pixelSize: T.font_display; font.family: T.font; Layout.fillWidth: true; elide: Text.ElideRight }
                    Flow {
                        Layout.fillWidth: true; spacing: T.s2
                        Repeater {
                            model: scalesView.notes
                            Rectangle {
                                required property var modelData
                                width: chip.implicitWidth + T.s3; height: 28; radius: T.r_pill
                                color: modelData.root ? T.accent : T.field_bg; border.color: T.plate_border
                                Text { id: chip; anchors.centerIn: parent; text: modelData.name + " " + modelData.deg; font.pixelSize: T.font_small; font.family: T.font; color: modelData.root ? T.accent_text : T.text }
                            }
                        }
                    }
                    Text {
                        visible: scalesView.exercise === 3 && scalesView.running && scalesView.question.deg !== undefined
                        text: "Toca el " + (scalesView.question.deg || "") + " " + (scalesView.question["in"] || "")
                        color: T.text; font.pixelSize: T.font_title; font.family: T.font
                    }
                    Text {
                        visible: scalesView.calibrating; text: "Toca en cada clic"
                        color: T.text; font.pixelSize: T.font_body; font.family: T.font
                    }
                    Text {
                        visible: !scalesView.calibrating && !scalesView.running && scalesView.exercise === 2 && scalesView.needsCalibration
                        text: "Primero se calibra el retardo de tu sonido (unos segundos)"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font
                    }
                    Text {
                        visible: text !== "" && !scalesView.calibrating; text: scalesView.about; Layout.fillWidth: true; wrapMode: Text.WordWrap
                        color: T.dim; font.pixelSize: T.font_body; font.family: T.font
                    }
                    Text { visible: scalesView.calibMsg !== ""; text: scalesView.calibMsg; color: T.warn; font.pixelSize: T.font_body; font.family: T.font }
                    Item { Layout.fillHeight: true }
                    Row {
                        spacing: T.s4
                        Btn { visible: scalesView.nextBox > 0; primary: true; text: "Seguir con la caja " + scalesView.nextBox; enabled: !scalesView.noAudio; onClicked: scalesView.goOn() }
                        Text { visible: scalesView.running; text: scalesView.stepText; color: T.text; font.pixelSize: T.font_body; font.family: T.font }
                        Text { visible: scalesView.running; text: scalesView.errors + " fallos"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
                        Repeater { model: scalesView.running ? [] : scalesView.summaryText; Text { required property string modelData; text: modelData; color: T.text; font.pixelSize: T.font_body; font.family: T.font } }
                    }
                    Text { visible: scalesView.error !== ""; text: scalesView.error; color: T.danger; font.pixelSize: T.font_small; font.family: T.font }
                }
            }
            Readout { compact: fl.width < T.w_medium; Layout.preferredWidth: implicitWidth; Layout.preferredHeight: implicitHeight; Layout.alignment: Qt.AlignTop }
        }
        Neck {
            id: neckv
            gap: Math.max(T.string_gap * 0.7, Math.min(T.string_gap * 1.5, (fl.height - rail.height - cardRow.height - (lane.visible ? lane.implicitHeight + T.s3 : 0) - help.implicitHeight - 3 * T.s3 - fixedH) / 6))
            Layout.fillWidth: true; Layout.preferredHeight: implicitHeight
            scalesMode: true; canPractice: false
            marks: scalesView.marks; box: scalesView.boxInfo; targets: scalesView.targets; heat: ({}); zone: 24; activeString: 0
            onBoxHere: (s, f) => scalesView.boxHere(s, f)
        }
        TimingLane { id: lane; items: scalesView.lane; visible: scalesView.exercise === 2; Layout.fillWidth: true }
        Text { id: help; text: scalesView.help; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
    }
}
