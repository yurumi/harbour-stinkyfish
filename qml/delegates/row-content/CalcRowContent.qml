import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null
    readonly property var payload: nodeData && nodeData.payload ? nodeData.payload : ({})
    readonly property bool hasValidOperator: payload.operator === "+" || payload.operator === "-"
                                              || payload.operator === "*" || payload.operator === "/"

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        width: parent.width
        text: {
            if (content.payload.result_state === "invalid") {
                return qsTr("CALC · invalid result")
            }
            if (content.nodeData && content.nodeData.mode === 1) {
                if (content.payload.result_state !== "valid"
                        || typeof content.payload.result !== "string") {
                    return qsTr("CALC · result unavailable")
                }
                return qsTr("CALC · result: %1 · contribution: %2")
                    .arg(content.payload.result).arg(content.payload.operator)
            }
            if (!content.hasValidOperator || typeof content.payload.value !== "string"
                    || content.payload.value.trim().length === 0) {
                return qsTr("CALC data unavailable")
            }
            return qsTr("CALC · operator: %1 · stored value: %2")
                .arg(content.payload.operator).arg(content.payload.value)
        }
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        color: Theme.highlightColor
    }

    NodeDescription { nodeData: content.nodeData }
}
