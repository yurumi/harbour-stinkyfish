import QtQuick 2.0
import Sailfish.Silica 1.0

Item {
    id: content
    property var nodeData
    width: parent ? parent.width : 0
    implicitHeight: contentColumn.implicitHeight

    Column {
        id: contentColumn
        width: parent.width
        spacing: Theme.paddingSmall

        Label {
            text: "NOTE"
            color: Theme.highlightColor
            font.pixelSize: Theme.fontSizeTiny
        }

        Label {
            width: parent.width
            text: content.nodeData ? content.nodeData.description : ""
            wrapMode: Text.WordWrap
            font.pixelSize: Theme.fontSizeSmall
        }
    }
}
