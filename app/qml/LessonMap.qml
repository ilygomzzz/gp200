import QtQuick
import QtQuick.Layouts

// "Aprender" entry (spec 007): eight stations on a serpentine string-like path. Arrows walk the path, Enter opens, "Continuar" = last block.
FocusScope {
    id: map
    signal showRoute()
    readonly property bool compact: width < T.w_medium
    readonly property int cols: 4
    readonly property int d: compact ? T.map_node_c : T.map_node
    readonly property int gap: compact ? T.s6 * 2 : T.map_gap - T.map_node  // space between stations
    readonly property int cell: d + gap
    readonly property var lessons: trainer.lessons
    function col(i) { var r = Math.floor(i / cols), c = i % cols; return r % 2 === 0 ? c : cols - 1 - c }
    function nodeX(i) { return col(i) * cell }
    function nodeY(i) { return Math.floor(i / cols) * (d + 3 * T.s6 + T.s4) }
    function focusNode(i) { if (i >= 0 && i < nodes.count) nodes.itemAt(i).forceActiveFocus() }
    Keys.onPressed: (e) => {
        if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && trainer.lastLesson !== "") trainer.openLesson(trainer.lastLesson)
        else if (e.key === Qt.Key_Right || e.key === Qt.Key_Down || e.key === Qt.Key_Left || e.key === Qt.Key_Up) focusNode(0)
        else return
        e.accepted = true
    }
    Text {
        x: T.s6; y: T.s5; text: "Aprender"; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true
    }
    RowLayout {  // the next step of the route (spec 013)
        anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: T.s6; rightMargin: T.s6; topMargin: T.s6 + T.s5 + T.s2 }
        spacing: T.s3
        Text {
            Layout.maximumWidth: implicitWidth + 1; Layout.fillWidth: true; elide: Text.ElideRight
            text: route.next.id ? "Te toca el paso " + (route.next.i + 1) + " de " + route.next.total + ": " + route.next.title : "Has completado la ruta"
            color: T.text; font.pixelSize: T.font_body; font.family: T.font
        }
        Btn { visible: route.next.id !== undefined; primary: true; text: "Empezar"; onClicked: route.goOn() }
        Btn { text: "Ver la ruta"; onClicked: map.showRoute() }
        Item { Layout.fillWidth: true }
    }
    Item {
        id: grid
        anchors.centerIn: parent
        width: (map.cols - 1) * map.cell + map.d; height: map.nodeY(7) + map.d + 2 * T.s6
        Repeater {  // path segments between consecutive centres
            model: 7
            Rectangle {
                required property int index
                readonly property bool horiz: map.nodeY(index) === map.nodeY(index + 1)
                x: horiz ? Math.min(map.nodeX(index), map.nodeX(index + 1)) + map.d : map.nodeX(index) + map.d / 2 - 1
                y: horiz ? map.nodeY(index) + map.d / 2 - 1 : map.nodeY(index) + map.d + 2 * T.s6
                width: horiz ? map.gap : 2
                height: horiz ? 2 : map.nodeY(index + 1) - y
                color: T.metal; opacity: index === 0 ? 1 : 0.5
            }
        }
        Repeater {
            id: nodes
            model: map.lessons
            LessonNode {
                required property int index
                required property var modelData
                x: map.nodeX(index); y: map.nodeY(index)
                lesson: modelData.id; title: modelData.name; pct: modelData.pct; open: modelData.open; compact: map.compact
                KeyNavigation.priority: KeyNavigation.BeforeItem
                Keys.onLeftPressed: map.focusNode(index - 1)
                Keys.onUpPressed: map.focusNode(index - 1)
                Keys.onRightPressed: map.focusNode(index + 1)
                Keys.onDownPressed: map.focusNode(index + 1)
                onActivated: trainer.openLesson(modelData.id)
            }
        }
    }
    Rectangle {  // today's session (spec 008 E)
        anchors { right: parent.right; bottom: parent.bottom; rightMargin: T.s6; bottomMargin: T.s5 }
        width: td.implicitWidth + 2 * T.s4; height: td.implicitHeight + 2 * T.s3
        radius: T.r_plate; color: T.plate; border.color: T.plate_border
        ColumnLayout {
            id: td
            anchors.centerIn: parent; spacing: T.s2
            Text { text: today.line; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
            Text { visible: !map.compact; text: today.plan.map(function (b) { return b.lesson + ": " + b.ex }).join("\n"); color: T.text; font.pixelSize: T.font_small; font.family: T.font; lineHeight: 1.25 }
            Btn { primary: true; text: "Sesión de hoy (16 min)"; onClicked: today.start() }
        }
    }
    Btn {
        visible: trainer.lastLesson !== ""
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: T.s6; bottomMargin: T.s5 }
        text: "Continuar: " + (function() { for (var i = 0; i < map.lessons.length; i++) if (map.lessons[i].id === trainer.lastLesson) return map.lessons[i].name; return "" })() + "  ⏎"
        onClicked: trainer.openLesson(trainer.lastLesson)
    }
}
