import QtQuick
import QtQuick.Layouts

// Today's session (spec 008 E): which block, how much of it is left (the clock only runs while an exercise does), next / end.
Rectangle {
    id: bar
    height: 48
    radius: T.r_card; color: T.plate; border.color: T.plate_border
    RowLayout {
        anchors { fill: parent; leftMargin: T.s4; rightMargin: T.s2 }
        spacing: T.s3
        Text {
            Layout.fillWidth: true; elide: Text.ElideRight
            text: "Sesión de hoy, " + (today.now.i || 0) + " de " + (today.now.n || 0) + "  ·  " + (today.now.lesson || "") + ": " + (today.now.ex || "")
            color: T.text; font.pixelSize: T.font_body; font.family: T.font
        }
        Text { text: today.now.left || ""; color: T.accent; font.pixelSize: T.font_title; font.family: T.font; font.bold: true }
        Btn { text: today.now.i === today.now.n ? "Acabar" : "Siguiente"; onClicked: today.next() }
        Btn { text: "Dejarlo"; onClicked: today.end() }
    }
}
