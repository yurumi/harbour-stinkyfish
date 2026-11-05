import QtQuick 2.0
import Sailfish.Silica 1.0

Label {
    property var nodeData: null

    width: parent ? parent.width : 0
    text: nodeData && nodeData.description ? nodeData.description : ""
    visible: text.length > 0
    textFormat: Text.PlainText
    wrapMode: Text.Wrap
    font.pixelSize: Theme.fontSizeSmall
    color: Theme.secondaryHighlightColor
}
