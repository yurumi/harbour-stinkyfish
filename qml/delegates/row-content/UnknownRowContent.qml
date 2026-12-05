import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null
    property string actionError: ""
    property bool selectionMode: false
    property bool actionPendingMode: false

    width: parent ? parent.width : 0
    spacing: Theme.paddingSmall

    Label {
        width: parent.width
        text: content.nodeData && content.nodeData.title ? content.nodeData.title : ""
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeLarge
        color: Theme.highlightColor
    }

    Label {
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
        width: parent.width
        text: qsTr("Unsupported node type: %1")
            .arg(content.nodeData && content.nodeData.type ? content.nodeData.type : qsTr("(missing)"))
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        color: Theme.highlightColor
    }

    NodeDescription { nodeData: content.nodeData }

    Label {
        width: parent.width
        visible: content.actionError.length > 0
        text: content.actionError
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: Theme.fontSizeSmall
        color: Theme.highlightColor
    }
}
