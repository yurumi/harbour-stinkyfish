import QtQuick 2.0
import Sailfish.Silica 1.0

import "../../delegates/row-content"

Column {
    id: content

    property var nodeData: null
    property string actionError: ""
    property bool selectionMode: false
    property bool actionPendingMode: false
    readonly property var payload: nodeData && nodeData.payload ? nodeData.payload : ({})
    readonly property bool hasValidOperator: payload.operator === "+" || payload.operator === "-"
                                              || payload.operator === "*" || payload.operator === "/"

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        id: titleLabel
        width: parent.width
        text: content.nodeData && content.nodeData.title ? content.nodeData.title : ""
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeLarge
        color: Theme.highlightColor
    }

    Label {
        id: childrenCountLabel
        width: parent.width
        text: content.nodeData
              ? (content.nodeData.num_children === 1
                 ? qsTr("1 child")
                 : qsTr("%1 children").arg(content.nodeData.num_children))
              : ""
        textFormat: Text.PlainText
        font.pixelSize: Theme.fontSizeSmall
        color: Theme.secondaryColor
    }

    Label {
        id: resultLabel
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

    Label {
        id: actionErrorLabel
        width: parent.width
        visible: content.actionError.length > 0
        text: content.actionError
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        color: Theme.highlightColor
    }
}
