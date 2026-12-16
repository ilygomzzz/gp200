import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// "Aprender" tab (spec 006/007): the lesson map, or a lesson page (strip on top, card + tuner dial, neck).
// Page keys: 1..5 exercise, Intro start/stop, Esc stop, Espacio skip, R listen again, H hint / explain, -/+ tempo, P progress, Alt+Left / Backspace back to the map.
FocusScope {
    id: page
    focus: true
    objectName: "trainerPage"
    property bool onRoute: false  // without an open lesson: the route instead of the map
    readonly property bool drilling: ["chords", "build", "theory", "tech", "ear", "compose", "check"].indexOf(trainer.lesson) >= 0
    onVisibleChanged: if (visible) forceActiveFocus()
    Keys.onPressed: (e) => {
        if (trainer.lesson === "") {
            if (!page.onRoute || (e.key !== Qt.Key_Escape && e.key !== Qt.Key_Backspace)) return
            page.onRoute = false
            e.accepted = true
            return
        }
        if (trainer.lesson === "scales") {
            if (e.key >= Qt.Key_1 && e.key <= Qt.Key_4) scalesView.choose(e.key - Qt.Key_0)
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { scalesView.running ? scalesView.stop() : scalesView.start() }
            else if (e.key === Qt.Key_Escape) scalesView.stop()
            else if (e.key === Qt.Key_Left && !(e.modifiers & Qt.AltModifier) && !scalesView.running) scalesView.stepBox(-1)
            else if (e.key === Qt.Key_Right && !scalesView.running) scalesView.stepBox(1)
            else if (e.key === Qt.Key_Minus) scalesView.nudgeBpm(-5)
            else if (e.key === Qt.Key_Plus) scalesView.nudgeBpm(5)
            else if (e.key === Qt.Key_G) scalesView.cycleView()
            else if (e.key === Qt.Key_Backspace || (e.key === Qt.Key_Left && (e.modifiers & Qt.AltModifier))) trainer.back()
            else return
            e.accepted = true
            return
        }
        if (page.drilling) {
            if (e.key >= Qt.Key_1 && e.key <= Qt.Key_5) drill.choose(e.key - Qt.Key_0)
            else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) drill.toggle()
            else if (e.key === Qt.Key_Escape) drill.stop()
            else if (e.key === Qt.Key_Space) drill.skip()
            else if (e.key === Qt.Key_R) drill.act("again")
            else if (e.key === Qt.Key_H) drill.act("hint")
            else if (e.key === Qt.Key_Minus) drill.nudgeBpm(-5)
            else if (e.key === Qt.Key_Plus) drill.nudgeBpm(5)
            else if (e.key === Qt.Key_Backspace || (e.key === Qt.Key_Left && (e.modifiers & Qt.AltModifier))) trainer.back()
            else return
            e.accepted = true
            return
        }
        if (e.key >= Qt.Key_1 && e.key <= Qt.Key_3) trainer.choose(e.key - Qt.Key_0)
        else if (e.key === Qt.Key_Return || e.key === Qt.Key_Enter) { trainer.running ? trainer.stop() : (trainer.exercise > 0 && trainer.audio !== "error" && trainer.start()) }
        else if (e.key === Qt.Key_Escape) trainer.stop()
        else if (e.key === Qt.Key_Space) trainer.skip()
        else if (e.key === Qt.Key_P) trainer.toggleProgress()
        else if (e.key === Qt.Key_Backspace || (e.key === Qt.Key_Left && (e.modifiers & Qt.AltModifier))) trainer.back()
        else return
        e.accepted = true
    }
    // a hidden list keeps the focus and would take Intro from the exercise: the keys go to what is on screen
    Item { id: lessonKeys; visible: trainer.lesson !== ""; onVisibleChanged: if (visible) forceActiveFocus() }
    LessonMap { anchors.fill: parent; visible: trainer.lesson === "" && !page.onRoute; onVisibleChanged: if (visible) forceActiveFocus(); onShowRoute: page.onRoute = true }
    RoutePage { anchors.fill: parent; visible: trainer.lesson === "" && page.onRoute; onBack: page.onRoute = false }
    StepBar { id: stepBar; anchors { left: parent.left; right: parent.right; top: parent.top } visible: trainer.lesson !== "" && route.now.id !== undefined }
    SessionBar { id: session; anchors { left: parent.left; right: parent.right; top: parent.top } visible: trainer.lesson !== "" && today.now.i !== undefined }
    Item {
        id: area
        anchors { fill: parent; topMargin: session.visible || stepBar.visible ? session.height + T.s3 : 0 }
    }
    DrillPage { anchors.fill: area; visible: page.drilling }
    ScalesPage { id: sp; anchors.fill: area; visible: trainer.lesson === "scales" }
    Flickable {
        id: fl
        anchors.fill: area
        visible: trainer.lesson === "neck"
        contentWidth: width; contentHeight: main.implicitHeight; clip: true; boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { }
        ColumnLayout {
            id: main
            width: fl.width; spacing: T.s3
            TrainerRail { id: rail; Layout.fillWidth: true }
            InlineBar {
                id: confirm
                visible: false; Layout.fillWidth: true; text: "¿Borrar todo el progreso?"
                Btn { text: "Borrar"; onClicked: { confirm.visible = false; trainer.resetStats(0, 0) } }
                Btn { text: "Cancelar"; onClicked: confirm.visible = false }
                Item { Layout.fillWidth: true }
            }
            RowLayout {
                id: cardRow
                Layout.fillWidth: true; spacing: T.s3
                ExerciseCard { Layout.fillWidth: true; Layout.preferredHeight: 220; onAskReset: confirm.visible = true }
                Readout { compact: fl.width < T.w_medium; Layout.preferredWidth: implicitWidth; Layout.preferredHeight: implicitHeight; Layout.alignment: Qt.AlignTop }
            }
            Text {
                visible: trainer.wetHint; Layout.fillWidth: true
                text: "Para practicar, usa un preset limpio (sin delay ni reverb)."
                color: T.dim; font.pixelSize: T.font_small; font.family: T.font
            }
            Neck {
                id: neckv
                // the neck takes the spare height (strings spread up to 1.5x), the rest stays below it
                gap: Math.max(T.string_gap, Math.min(T.string_gap * 1.5, (fl.height - rail.height - cardRow.height - helpText.height - 4 * T.s3 - fixedH) / 6))
                Layout.fillWidth: true; Layout.preferredHeight: implicitHeight
                targets: trainer.targets; heat: trainer.heat; zone: trainer.zone; activeString: trainer.activeString
                canPractice: !trainer.running && trainer.audio !== "error"
                onInfo: (s, f) => trainer.posInfo(s, f)
                onPractice: (s, f) => trainer.practice(s, f)
                onResetPos: (s, f) => trainer.resetStats(s, f)
            }
            Text { id: helpText; text: trainer.help; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
            StatusPill { Layout.alignment: Qt.AlignLeft; text: ""; error: trainer.error !== ""; visible: trainer.error !== "" }
        }
    }
}
