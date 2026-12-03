import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Exercise, zone and notes controls + counters. Wide = 288 px column; compact = one row of combos above the card.
Item {
    id: rail
    property bool compact: false
    readonly property bool locked: trainer.running
    readonly property bool noAudio: trainer.audio === "error"
    readonly property bool canStart: trainer.exercise > 0 && !noAudio
    implicitHeight: compact ? 48 : col.implicitHeight

    ColumnLayout {
        id: col
        visible: !rail.compact
        width: parent.width; spacing: T.s3
        Text { text: "Notas del mástil"; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true }
        Repeater {
            model: ["Nota en cuerda", "Todas las notas", "Punto en el mástil"]
            Rectangle {
                required property int index
                required property string modelData
                Layout.fillWidth: true; implicitHeight: 36; radius: T.r_tile
                color: trainer.exercise === index + 1 ? T.sel_fill : "transparent"
                border.width: activeFocus ? 2 : 1; border.color: activeFocus ? T.accent : trainer.exercise === index + 1 ? T.sel_border : "transparent"
                opacity: rail.locked && trainer.exercise !== index + 1 ? 0.5 : 1
                activeFocusOnTab: !rail.locked
                Accessible.role: Accessible.RadioButton; Accessible.name: modelData
                Keys.onPressed: (e) => { if (e.key === Qt.Key_Space || e.key === Qt.Key_Return) { trainer.choose(index + 1); e.accepted = e.key === Qt.Key_Space } }
                Row {
                    anchors { verticalCenter: parent.verticalCenter; left: parent.left; leftMargin: T.s3 }
                    spacing: T.s2
                    Text { text: trainer.exercise === index + 1 ? "●" : "○"; color: trainer.exercise === index + 1 ? T.accent : T.dim; font.pixelSize: T.font_body }
                    Text { text: modelData; color: T.text; font.pixelSize: T.font_body; font.family: T.font }
                }
                Text { anchors { right: parent.right; rightMargin: T.s3; verticalCenter: parent.verticalCenter } text: index + 1; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
                MouseArea { anchors.fill: parent; enabled: !rail.locked; onClicked: trainer.choose(index + 1) }
            }
        }
        Text { text: "Zona"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        Seg { labels: ["Hasta el 12", "Todo"]; current: trainer.zone === 12 ? 0 : 1; locked: rail.locked; onPicked: (i) => trainer.setZone(i === 0 ? 12 : 24) }
        Text { text: "Cuerdas"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        StringPicker { locked: rail.locked }
        Text { text: "Notas"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        Seg { labels: ["Naturales", "Todas"]; current: trainer.notes === "nat" ? 0 : 1; locked: rail.locked; onPicked: (i) => trainer.setNotes(i === 0 ? "nat" : "all") }
        Btn {
            Layout.fillWidth: true; primary: true
            text: trainer.running ? "Parar  Esc" : "Empezar  ⏎"
            enabled: trainer.running || rail.canStart
            tip: rail.noAudio ? "Sin audio: no se puede comprobar lo que tocas" : ""
            ToolTip.visible: rail.noAudio && hovered; ToolTip.text: "Sin audio: no se puede comprobar lo que tocas"
            onClicked: trainer.running ? trainer.stop() : trainer.start()
        }
        RowLayout {
            Layout.fillWidth: true; Layout.topMargin: T.s2
            Repeater {
                model: [["Aciertos", trainer.counters.hits], ["Fallos", trainer.counters.misses], ["Racha", trainer.counters.streak]]
                Column {
                    required property var modelData
                    Layout.fillWidth: true
                    Text { text: modelData[1]; color: T.text; font.pixelSize: T.font_display; font.family: T.font; anchors.horizontalCenter: parent.horizontalCenter }
                    Text { text: modelData[0]; color: T.dim; font.pixelSize: T.font_small; font.family: T.font; anchors.horizontalCenter: parent.horizontalCenter }
                }
            }
        }
        Text { text: "Mejor racha " + trainer.counters.best; color: T.dim; font.pixelSize: T.font_body; font.family: T.font }
        Btn { text: trainer.progress ? "Volver  P" : "Ver progreso  P"; enabled: !trainer.running; onClicked: trainer.toggleProgress() }
        Text { text: "Más adelante"; color: T.dim; font.pixelSize: T.font_body; font.family: T.font; Layout.topMargin: T.s3 }
        Repeater {
            model: ["Oído", "Acordes", "Técnicas"]
            RowLayout {
                required property string modelData
                Layout.fillWidth: true; opacity: 0.5
                Text { text: modelData; color: T.dim; font.pixelSize: T.font_body; font.family: T.font; Layout.fillWidth: true }
                Text { text: "Pronto"; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
            }
        }
    }
    RowLayout {
        visible: rail.compact
        width: parent.width; height: 48; spacing: T.s2
        ComboBox {
            implicitWidth: 170; implicitHeight: 32; enabled: !rail.locked
            model: ["Elige un ejercicio", "Nota en cuerda", "Todas las notas", "Punto en el mástil"]
            currentIndex: trainer.exercise
            onActivated: (i) => { if (i > 0) trainer.choose(i) }
            background: Rectangle { radius: T.r_pill; color: T.field_bg; border.color: T.field_border }
        }
        ComboBox {
            implicitWidth: 130; implicitHeight: 32; enabled: !rail.locked
            model: ["Hasta el 12", "Todo"]
            currentIndex: trainer.zone === 12 ? 0 : 1
            onActivated: (i) => trainer.setZone(i === 0 ? 12 : 24)
            background: Rectangle { radius: T.r_pill; color: T.field_bg; border.color: T.field_border }
        }
        ComboBox {
            implicitWidth: 120; implicitHeight: 32; enabled: !rail.locked
            model: ["Naturales", "Todas"]
            currentIndex: trainer.notes === "nat" ? 0 : 1
            onActivated: (i) => trainer.setNotes(i === 0 ? "nat" : "all")
            background: Rectangle { radius: T.r_pill; color: T.field_bg; border.color: T.field_border }
        }
        StringPicker { locked: rail.locked; chip: 28 }
        Btn {
            primary: true; text: trainer.running ? "Parar" : "Empezar"; enabled: trainer.running || rail.canStart
            ToolTip.visible: rail.noAudio && hovered; ToolTip.text: "Sin audio: no se puede comprobar lo que tocas"
            onClicked: trainer.running ? trainer.stop() : trainer.start()
        }
        Btn { text: trainer.progress ? "Volver" : "Progreso"; enabled: !trainer.running; onClicked: trainer.toggleProgress() }
        Item { Layout.fillWidth: true }
    }
}
