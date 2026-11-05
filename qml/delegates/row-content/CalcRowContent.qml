import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null
    readonly property var payload: nodeData && nodeData.payload ? nodeData.payload : ({})
    readonly property bool hasValueOperator: payload.operator === "+" || payload.operator === "-"
                                             || payload.operator === "*" || payload.operator === "/"

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        width: parent.width
        text: {
            if (content.payload.operator === "=") {
                return qsTr("CALC · result unavailable")
            }
            if (!content.hasValueOperator || typeof content.payload.value !== "string"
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
