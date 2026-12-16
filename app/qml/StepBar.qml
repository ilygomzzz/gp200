import QtQuick
import QtQuick.Layouts

// The route step being practised (spec 013): how far it is, and the next one once it is done.
Rectangle {
    id: bar
    readonly property var s: route.now
    height: 48
    radius: T.r_card; color: T.plate; border.color: s.done ? T.ok : T.plate_border
    RowLayout {
        anchors { fill: parent; leftMargin: T.s4; rightMargin: T.s2 }
        spacing: T.s3
        Text {
            Layout.fillWidth: true; elide: Text.ElideRight
            text: bar.s.to ? bar.s.to : (bar.s.done ? "Paso conseguido: " : "Ruta: ") + (bar.s.title || "")
            color: T.text; font.pixelSize: T.font_body; font.family: T.font
        }
        Text { text: bar.s.count || ""; color: bar.s.done ? T.ok : T.dim; font.pixelSize: T.font_body; font.family: T.font; font.bold: true }
        Btn { visible: bar.s.reading === true; primary: true; text: "Practicar"; onClicked: route.open(bar.s.id) }
        Btn { visible: !!bar.s.to; text: "Quedarme aquí"; onClicked: route.stay() }
        Btn { visible: bar.s.read === true && !bar.s.reading && !bar.s.to; text: "Explicación"; onClicked: route.read(bar.s.id) }
        Btn { visible: (bar.s.done === true || bar.s.free === true || !!bar.s.to) && !bar.s.reading; primary: true; text: bar.s.to ? "Ir ya" : "Siguiente paso"; onClicked: bar.s.to ? route.go() : route.goOn() }
    }
}
