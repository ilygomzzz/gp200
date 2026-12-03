import QtQuick
import QtQuick.Layouts

// The question (or the empty / idle / done / progress states). Feedback is colour/underline/shake; counters are glyph + number.
Rectangle {
    id: card
    property bool compact: false
    readonly property var q: trainer.question
    readonly property bool asking: trainer.running && q.ex !== undefined
    readonly property var fb: trainer.feedbackLine
    signal askReset()
    implicitHeight: 220
    Accessible.description: fb.text
    radius: T.r_plate; color: T.plate; border.color: T.plate_border

    function fmt(x) { return Number(x).toLocaleString(Qt.locale("es_ES"), "f", 1) + " s" }

    ColumnLayout {  // progress view
        visible: trainer.progress
        anchors { fill: parent; margins: T.s4 }
        spacing: T.s2
        Text { text: "Progreso"; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true }
        Text { text: "Más flojas"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        Text { visible: trainer.weakest.length === 0; text: "Aún no has practicado"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        Repeater {
            model: trainer.weakest
            Text { required property var modelData; text: modelData.text; color: T.text; font.pixelSize: T.font_body; font.family: T.font }
        }
    }
    Btn { visible: trainer.progress; anchors { right: parent.right; top: parent.top; margins: T.s4 }
        text: "Borrar progreso"; onClicked: card.askReset() }
    ColumnLayout {  // empty / idle / done
        visible: !trainer.progress && !card.asking
        anchors { fill: parent; margins: T.s4 }
        spacing: T.s2
        Text {
            text: trainer.exercise === 0 ? "Elige un ejercicio" : trainer.summary !== "" ? trainer.summary : "Pulsa Empezar (Intro)"
            color: T.text; font.pixelSize: trainer.summary !== "" ? T.font_title : T.font_display; font.family: T.font
            wrapMode: Text.WordWrap; Layout.fillWidth: true
        }
        Repeater {
            model: trainer.exercise === 0 ? ["Nota en cuerda: toca una nota en la cuerda pedida", "Todas las notas: encuentra todas las posiciones", "Punto en el mástil: toca el punto que se ilumina"] : []
            Text { required property string modelData; text: modelData; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        }
        Item { Layout.fillHeight: true }
        Counters { }
        Text { visible: trainer.error !== ""; text: trainer.error; color: T.danger; font.pixelSize: T.font_small; font.family: T.font }
    }
    RowLayout {  // running
        visible: !trainer.progress && card.asking
        anchors { fill: parent; margins: T.s4 }
        spacing: T.s5
        ColumnLayout {
            Layout.fillWidth: true; spacing: 0
            Text {
                text: q.ex === 3 ? "Toca el punto" : q.ex === 2 ? "Encuentra todas las" : "Toca"
                color: T.dim; font.pixelSize: T.font_body; font.family: T.font
            }
            RowLayout {
                spacing: T.s4
                Text {
                    id: askNote
                    visible: q.ex !== 3; text: q.name !== undefined ? q.name : ""
                    color: q.wait ? T.ok : T.text; font.pixelSize: T.font_jumbo; font.family: T.font; font.bold: true
                    Behavior on color { enabled: T.motion; ColorAnimation { duration: T.dur_m } }
                    Rectangle {  // wrong: underline
                        visible: card.fb.kind === "wrong" && !q.wait
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                        height: 3; color: T.danger
                    }
                    SequentialAnimation on x {
                        id: shake
                        running: false
                        NumberAnimation { to: 6; duration: T.dur_l / 8 }
                        NumberAnimation { to: -6; duration: T.dur_l / 4 }
                        NumberAnimation { to: 6; duration: T.dur_l / 4 }
                        NumberAnimation { to: 0; duration: T.dur_l / 4 }
                    }
                }
                Text {
                    visible: q.ex === 1; text: "en la " + q.ord + " cuerda"; color: T.text
                    font.pixelSize: T.font_title; font.family: T.font; Layout.alignment: Qt.AlignBottom; Layout.bottomMargin: T.s2
                }
                Text {
                    visible: q.ex === 2; text: q.count !== undefined ? q.count : ""; color: T.text
                    font.pixelSize: T.font_title; font.family: T.font; Layout.alignment: Qt.AlignBottom; Layout.bottomMargin: T.s2
                }
            }
            Text { visible: q.ex !== 3; text: q.letter !== undefined ? q.letter : ""; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
            Item { Layout.fillHeight: true }
            Counters { }
        }
        ColumnLayout {
            Layout.alignment: Qt.AlignTop | Qt.AlignRight; spacing: T.s2
            Text {
                Layout.alignment: Qt.AlignRight; text: card.fmt(trainer.elapsed)
                color: T.text; font.pixelSize: T.font_display; font.family: T.font
            }
            Row {
                Layout.alignment: Qt.AlignRight; spacing: T.s2
                Btn { text: "Saltar  Espacio"; onClicked: trainer.skip() }
                Btn { text: "Parar Esc"; onClicked: trainer.stop() }
            }
        }
    }
    Connections {
        target: trainer
        function onChanged() { if (T.motion && card.fb.kind === "wrong" && card.fb.n !== card.lastN) shake.restart(); card.lastN = card.fb.n || 0 }
    }
    property int lastN: 0
    component Counters: Row {
        spacing: T.s5
        Repeater {
            model: [[T.glyphs.ok, trainer.counters.hits, "Aciertos", T.ok], [T.glyphs.error, trainer.counters.misses, "Fallos", T.danger], [T.glyphs.streak, trainer.counters.streak, "Racha", T.warn]]
            Row {
                required property var modelData
                spacing: T.s2
                Accessible.name: modelData[2] + " " + modelData[1]
                Text { text: modelData[0]; color: modelData[3]; font.family: T.icon_font; font.pixelSize: T.font_title; anchors.verticalCenter: parent.verticalCenter }
                Text { text: modelData[1]; color: T.text; font.pixelSize: T.font_title; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
                HoverHandler { id: hh }
                Tip { text: modelData[2]; visible: hh.hovered }
            }
        }
    }
}
