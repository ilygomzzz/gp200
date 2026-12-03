import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// "Aprender" tab (spec 006): rail | card + readout + neck. Keys: 1/2/3 exercise, Intro start/stop, Esc stop, Espacio skip, P progress.
FocusScope {
    id: page
    property bool compact: false
    focus: true
    onVisibleChanged: if (visible) forceActiveFocus()
    Keys.onPressed: (e) => {
        if (e.key >= Qt.Key_1 && e.key <= Qt.Key_3) trainer.choose(e.key - Qt.Key_0)
        else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { trainer.running ? trainer.stop() : (trainer.exercise > 0 && trainer.audio !== "error" && trainer.start()) }
        else if (e.key === Qt.Key_Escape) trainer.stop()
        else if (e.key === Qt.Key_Space) trainer.skip()
        else if (e.key === Qt.Key_P) trainer.toggleProgress()
        else return
        e.accepted = true
    }
    RowLayout {
        anchors.fill: parent; spacing: T.s3
        TrainerRail { visible: !page.compact; compact: false; Layout.preferredWidth: 288; Layout.alignment: Qt.AlignTop }
        Flickable {
            id: fl
            Layout.fillWidth: true; Layout.fillHeight: true
            contentWidth: width; contentHeight: main.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { }
        ColumnLayout {
            id: main
            width: fl.width; spacing: T.s3
            TrainerRail { visible: page.compact; compact: true; Layout.fillWidth: true; Layout.preferredHeight: 48 }
            InlineBar {
                id: confirm
                visible: false; Layout.fillWidth: true; text: "¿Borrar todo el progreso?"
                Btn { text: "Borrar"; onClicked: { confirm.visible = false; trainer.resetStats(0, 0) } }
                Btn { text: "Cancelar"; onClicked: confirm.visible = false }
                Item { Layout.fillWidth: true }
            }
            ExerciseCard { Layout.fillWidth: true; Layout.preferredHeight: 168; compact: page.compact; onAskReset: confirm.visible = true }
            Readout { Layout.fillWidth: true; Layout.preferredHeight: 56 }
            Text {
                visible: trainer.wetHint; Layout.fillWidth: true
                text: "Para practicar, usa un preset limpio (sin delay ni reverb)."
                color: T.dim; font.pixelSize: T.font_small; font.family: T.font
            }
            Neck { Layout.fillWidth: true; Layout.preferredHeight: implicitHeight }
            Text { text: trainer.help; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
            StatusPill { Layout.alignment: Qt.AlignLeft; text: ""; error: trainer.error !== ""; visible: trainer.error !== "" }
        }
        }
    }
}
