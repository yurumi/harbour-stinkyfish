import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        width: parent.width
        text: qsTr("Unsupported node type: %1")
            .arg(content.nodeData && content.nodeData.type ? content.nodeData.type : qsTr("(missing)"))
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        color: Theme.highlightColor
    }

    NodeDescription { nodeData: content.nodeData }
}
