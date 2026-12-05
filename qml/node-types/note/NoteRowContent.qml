import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: content

    property var nodeData: null
    property string actionError: ""
    property bool selectionMode: false
    property bool actionPendingMode: false
    width: parent ? parent.width : 0
    spacing: actionError.length > 0 ? Theme.paddingSmall : 0

    Row {
        id: rowContent
        width: parent.width
        height: details.implicitHeight

        Column {
            id: details
            width: parent.width
            spacing: 0

            Item {
                width: parent.width
                height: title.implicitHeight + Theme.paddingMedium

                Text {
                    id: title
                    anchors.left: parent.left
                    anchors.right: childBadge.visible ? childBadge.left : parent.right
                    anchors.top: parent.top
                    text: content.nodeData && content.nodeData.title ? content.nodeData.title : ""
                    font.pixelSize: Theme.fontSizeLarge
                    clip: true
                    wrapMode: Text.Wrap
                    color: Theme.highlightColor
                }

                Rectangle {
                    id: childBadge
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    width: childCount.implicitWidth + Theme.paddingSmall * 2
                    height: childCount.implicitHeight + Theme.paddingSmall
                    radius: 5
                    color: Theme.rgba(Theme.secondaryHighlightColor, 0.3)
                    visible: content.nodeData && content.nodeData.num_children > 0
                    opacity: content.selectionMode ? 0 : 1

                    Text {
                        id: childCount
                        anchors.centerIn: parent
                        text: content.nodeData ? content.nodeData.num_children : 0
                        font.pixelSize: Theme.fontSizeSmall
                        color: Theme.primaryColor
                    }
                }
            }

            Item {
                width: parent.width
                visible: description.text.length > 0
                height: visible ? description.implicitHeight + Theme.pixelRatio * 2 : 0

                Rectangle {
                    anchors.top: parent.top
                    width: parent.width
                    height: Theme.pixelRatio
                    color: Theme.overlayBackgroundColor
                }

                Rectangle {
                    anchors.top: parent.top
                    anchors.topMargin: Theme.pixelRatio
                    width: parent.width
                    height: Theme.pixelRatio
                    color: Theme.highlightColor
                }

                Text {
                    id: description
                    anchors.top: parent.top
                    anchors.topMargin: Theme.pixelRatio * 2
                    width: parent.width
                    text: content.nodeData && content.nodeData.description ? content.nodeData.description : ""
                    font.pixelSize: Theme.fontSizeSmall
                    clip: true
                    wrapMode: Text.Wrap
                    color: Theme.secondaryHighlightColor
                }
            }
        }
    }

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
