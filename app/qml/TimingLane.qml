import QtQuick

// Timing lane (spec 007 B): one tick per judged note at its offset from the beat (centre = on the beat), green inside +-on_time_ms, early/late colours outside.
Rectangle {
    id: lane
    property var items: []
    implicitHeight: 40
    radius: T.r_card; color: T.plate; border.color: T.plate_border
    readonly property real half: (width - T.s4) / 2
    Rectangle { x: lane.width / 2 - 1; y: T.s1; width: 2; height: parent.height - 2 * T.s1; color: T.ink_soft }
    Rectangle {
        x: lane.width / 2 - lane.half * T.on_time_ms / T.lane_ms; width: 2 * lane.half * T.on_time_ms / T.lane_ms; y: T.s1; height: parent.height - 2 * T.s1
        color: T.ok; opacity: 0.25; radius: T.s1
    }
    Repeater {
        model: lane.items
        Rectangle {
            required property var modelData
            width: 4; height: lane.height - 2 * T.s2; y: T.s2; radius: 2
            x: lane.width / 2 + lane.half * modelData.ms / T.lane_ms - 2
            color: modelData.kind === "ok" ? T.ok : modelData.kind === "early" ? T.early : T.late
        }
    }
    Text { x: T.s2; anchors.verticalCenter: parent.verticalCenter; text: "pronto"; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
    Text { anchors { right: parent.right; rightMargin: T.s2; verticalCenter: parent.verticalCenter } text: "tarde"; color: T.dim; font.pixelSize: T.font_small; font.family: T.font }
}
