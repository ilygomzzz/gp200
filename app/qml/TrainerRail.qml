import QtQuick
import QtQuick.Controls

// Top strip of the Mástil page (spec 007): back to the map, title, exercise / zone / notes / strings, start, progress. Wraps when narrow.
Item {
    id: rail
    readonly property bool locked: trainer.running
    readonly property bool noAudio: trainer.audio === "error"
    readonly property bool canStart: trainer.exercise > 0 && !noAudio
    implicitHeight: Math.max(48, flow.height)
    Flow {
        id: flow
        width: parent.width; spacing: T.s3
        Row {
            spacing: T.s2; height: 32
            Btn { glyph: T.glyphs.back; tip: "Volver al mapa"; onClicked: trainer.back() }
            Text { text: "Mástil"; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true; anchors.verticalCenter: parent.verticalCenter }
        }
        Seg {
            labels: ["Nota en cuerda", "Todas", "Punto"]; current: trainer.exercise - 1; locked: rail.locked
            onPicked: (i) => trainer.choose(i + 1)
        }
        Row {
            spacing: T.s2; height: 32
            Text { text: "Zona"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
            Seg { labels: ["Hasta el 12", "Todo"]; current: trainer.zone === 12 ? 0 : 1; locked: rail.locked; onPicked: (i) => trainer.setZone(i === 0 ? 12 : 24) }
        }
        Row {
            spacing: T.s2; height: 32
            Text { text: "Notas"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
            Seg { labels: ["Naturales", "Todas"]; current: trainer.notes === "nat" ? 0 : 1; locked: rail.locked; onPicked: (i) => trainer.setNotes(i === 0 ? "nat" : "all") }
        }
        Row {
            spacing: T.s2; height: 32
            Text { text: "Cuerdas"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font; anchors.verticalCenter: parent.verticalCenter }
            StringPicker { locked: rail.locked; chip: 28 }
        }
        Btn {
            primary: true; text: trainer.running ? "Parar" : "Empezar"; enabled: trainer.running || rail.canStart
            tip: rail.noAudio ? "Sin audio: no se puede comprobar lo que tocas" : ""
            onClicked: trainer.running ? trainer.stop() : trainer.start()
        }
        Btn { text: trainer.progress ? "Volver" : "Progreso"; enabled: !trainer.running; onClicked: trainer.toggleProgress() }
    }
}
