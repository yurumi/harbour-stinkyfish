import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        width: parent.width
        text: qsTr("NOTE")
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeTiny
        color: Theme.highlightColor
    }

    NodeDescription { nodeData: content.nodeData }
}
