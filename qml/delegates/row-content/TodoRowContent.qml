import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null
    readonly property var payload: nodeData && nodeData.payload ? nodeData.payload : ({})
    readonly property bool hasStatus: typeof payload.status === "number"
                                      && isFinite(payload.status)
                                      && payload.status >= 0 && payload.status <= 100
    readonly property bool hasComputedProgress: typeof payload.progress === "number"
                                                && isFinite(payload.progress)
                                                && payload.progress >= 0 && payload.progress <= 100

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        width: parent.width
        text: {
            if (content.payload.progress_mode === 1) {
                if (!content.hasComputedProgress) {
                    return qsTr("TODO · automatic progress unavailable")
                }
                return qsTr("TODO · %1%").arg(content.payload.progress)
            }
            if (content.payload.progress_mode !== 0 || !content.hasStatus) {
                return qsTr("TODO progress unavailable")
            }
            return qsTr("TODO · %1%").arg(content.payload.status)
        }
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        font.italic: content.payload.progress_mode === 1
        color: Theme.highlightColor
    }

    NodeDescription { nodeData: content.nodeData }
}
