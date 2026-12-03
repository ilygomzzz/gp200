import QtQuick
import QtQuick.Layouts

// The question (or the empty / idle / done / progress states). Counters join the card in compact layouts.
Rectangle {
    id: card
    property bool compact: false
    readonly property var q: trainer.question
    readonly property bool asking: trainer.running && q.ex !== undefined
    readonly property var fb: trainer.feedbackLine
    signal askReset()
    implicitHeight: 168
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
                    visible: q.ex !== 3; text: q.name !== undefined ? q.name : ""
                    color: T.text; font.pixelSize: T.font_hero; font.family: T.font; font.bold: true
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
            Text {
                visible: fb.text !== ""
                text: (fb.kind === "wrong" ? T.glyphs.error : T.glyphs.ok) + "  " + fb.text
                color: fb.kind === "wrong" ? T.danger : fb.kind === "ok" ? T.ok : T.dim
                font.pixelSize: T.font_body; font.family: T.font
            }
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
    Row {  // compact: counters inside the card
        visible: card.compact && !trainer.progress
        anchors { right: parent.right; bottom: parent.bottom; margins: T.s3 }
        spacing: T.s4
        Repeater {
            model: [["Aciertos", trainer.counters.hits], ["Fallos", trainer.counters.misses], ["Racha", trainer.counters.streak]]
            Column {
                required property var modelData
                Text { text: modelData[1]; color: T.text; font.pixelSize: T.font_title; font.family: T.font; anchors.horizontalCenter: parent.horizontalCenter }
                Text { text: modelData[0]; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
            }
        }
    }
}
