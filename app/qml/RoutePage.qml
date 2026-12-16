import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// The learning route (spec 013): every step in order, the one to do now already open. Up/down choose, Enter starts, Esc goes back to the map.
FocusScope {
    id: page
    signal back()
    function goNext() { list.currentIndex = route.next.i !== undefined ? route.next.i : 0; list.positionViewAtIndex(list.currentIndex, ListView.Center) }
    onVisibleChanged: if (visible) { list.forceActiveFocus(); Qt.callLater(goNext) }
    RowLayout {
        id: head
        anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: T.s3 }
        spacing: T.s3
        Btn { text: "← Mapa"; onClicked: page.back() }
        Text { text: "Tu ruta"; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true }
        Text {
            Layout.fillWidth: true; elide: Text.ElideRight
            text: "Cada día: 10 minutos del paso que toca y luego la «Sesión de hoy» para repasar."
            color: T.dim; font.pixelSize: T.font_body; font.family: T.font
        }
    }
    ListView {
        id: list
        anchors { left: parent.left; right: parent.right; top: head.bottom; bottom: foot.top; topMargin: T.s3; bottomMargin: T.s2 }
        clip: true; spacing: T.s1; focus: true; boundsBehavior: Flickable.StopAtBounds; highlightMoveDuration: 0
        ScrollBar.vertical: ScrollBar { }
        model: route.steps
        onModelChanged: if (page.visible) Qt.callLater(page.goNext)
        Keys.onPressed: (e) => {
            if (e.key !== Qt.Key_Return && e.key !== Qt.Key_Enter) return
            if (list.currentItem) route.open(list.currentItem.modelData.id)
            e.accepted = true
        }
        delegate: Column {
            id: row
            required property int index
            required property var modelData
            readonly property bool open: ListView.isCurrentItem
            width: ListView.view.width - T.s4
            Text {  // the stage, above its first step
                visible: text !== ""; topPadding: row.index ? T.s4 : 0; bottomPadding: T.s2; leftPadding: T.s2
                text: row.modelData.stage; color: T.text; font.pixelSize: T.font_title; font.family: T.font; font.bold: true
            }
            Rectangle {
                width: row.width; height: col.implicitHeight + 2 * T.s2
                radius: T.r_tile; color: row.open ? T.plate : ma.containsMouse ? T.sel_fill : "transparent"
                border.width: 1; border.color: row.open ? T.accent : "transparent"
                Accessible.role: Accessible.ListItem; Accessible.name: row.modelData.title + ", " + (row.modelData.done ? "hecho" : modelData.count)
                MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; onClicked: { list.currentIndex = row.index; list.forceActiveFocus() } }
                ColumnLayout {
                    id: col
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: T.s2 }
                    spacing: T.s2
                    RowLayout {
                        spacing: T.s3
                        Text {
                            Layout.preferredWidth: T.s6; horizontalAlignment: Text.AlignHCenter
                            text: row.modelData.done ? T.glyphs.ok : row.modelData.n; color: row.modelData.done ? T.ok : T.dim
                            font.pixelSize: row.modelData.done ? T.font_title : T.font_body; font.family: row.modelData.done ? T.icon_font : T.font
                        }
                        Text { Layout.fillWidth: true; elide: Text.ElideRight; text: row.modelData.title; color: row.modelData.done && !row.open ? T.dim : T.text; font.pixelSize: T.font_body; font.family: T.font; font.bold: row.open }
                        Text { text: row.modelData.lesson + "  ·  " + (row.modelData.count); color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
                    }
                    Text {
                        visible: row.open; Layout.fillWidth: true; Layout.leftMargin: T.s6 + T.s3; wrapMode: Text.WordWrap
                        text: row.modelData.why; color: T.text; font.pixelSize: T.font_body; font.family: T.font
                    }
                    RowLayout {
                        visible: row.open; Layout.leftMargin: T.s6 + T.s3; spacing: T.s2
                        Btn { primary: true; text: row.modelData.done ? "Repasar" : "Empezar"; onClicked: route.open(row.modelData.id) }
                        Btn { visible: row.modelData.read; text: "Leer la explicación"; onClicked: route.read(row.modelData.id) }
                        Btn { visible: !row.modelData.done || row.modelData.marked; text: row.modelData.marked ? "Volver a ponerlo" : "Ya me lo sé"; onClicked: route.mark(row.modelData.id, !row.modelData.marked) }
                    }
                }
            }
        }
    }
    Text {
        id: foot
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        wrapMode: Text.WordWrap
        text: "Los pasos se marcan solos. Una nota, un acorde o un intervalo cuenta con tres intentos o más y un 80 % a la primera en los cinco últimos. Al conseguir un paso se abre el siguiente. Puedes abrir cualquier paso, aunque no le toque."
        color: T.dim; font.pixelSize: T.font_small; font.family: T.font
    }
}
