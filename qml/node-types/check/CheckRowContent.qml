import QtQuick 2.0
import Sailfish.Silica 1.0

import "../../delegates/row-content" as SharedRowContent
import "CheckCompletionAction.js" as CheckCompletionAction

Column {
    id: content

    property var nodeData: null
    property string actionError: ""
    property bool selectionMode: false
    property bool actionPendingMode: false
    readonly property var payload: nodeData && nodeData.payload ? nodeData.payload : ({})
    readonly property bool isChecked: payload.is_checked === true
    readonly property string completionAction: payload.completion_action
                                                ? payload.completion_action
                                                : CheckCompletionAction.KEEP_IN_PLACE
    readonly property bool deletesOnCompletion: completionAction === CheckCompletionAction.DELETE
    readonly property int controlSize: 100 * Theme.pixelRatio
    readonly property int deleteRemorseTimeout: 2000

    signal deleteRequested()
    signal refreshRequested()

    width: parent ? parent.width : 0
    spacing: actionError.length > 0 ? Theme.paddingSmall : 0

    function activateControl() {
        if (!nodeData || selectionMode || actionPendingMode) {
            return
        }
        if (deletesOnCompletion) {
            deleteRemorse.execute(
                content,
                qsTr("Deleting"),
                function() { content.deleteRequested() },
                content.deleteRemorseTimeout
            )
            return
        }

        var result = appWindow.setCheckState(nodeData.id, !isChecked)
        if (!result || result.success !== true) {
            actionError = qsTr("CHECK update failed: %1").arg(
                              result && result.error ? result.error : qsTr("Unknown error")
                          )
            return
        }
        actionError = ""
        refreshRequested()
    }

    Row {
        id: checkRow
        width: parent.width
        height: Math.max(details.implicitHeight, content.controlSize)
        spacing: Theme.paddingLarge

        Item {
            id: control
            width: content.controlSize
            height: checkRow.height

            Image {
                id: deleteIcon
                anchors.centerIn: parent
                width: 64 * Theme.pixelRatio
                height: width
                source: "image://theme/icon-m-delete"
                visible: content.deletesOnCompletion
            }

            Rectangle {
                id: checkbox
                anchors.centerIn: parent
                width: 58 * Theme.pixelRatio
                height: width
                radius: 5 * Theme.pixelRatio
                color: content.isChecked
                       ? "#4CAF50"
                       : "transparent"
                border.width: Theme.pixelRatio * 2
                border.color: content.isChecked
                              ? "#4CAF50"
                              : Theme.secondaryHighlightColor
                visible: !content.deletesOnCompletion

                Text {
                    anchors.centerIn: parent
                    text: "✓"
                    visible: content.isChecked
                    color: "#FFFFFF"
                    font.pixelSize: 42 * Theme.pixelRatio
                }
            }

            MouseArea {
                anchors.fill: parent
                enabled: !content.selectionMode && !content.actionPendingMode
                onPressed: mouse.accepted = true
                onClicked: content.activateControl()
            }
        }

        Column {
            id: details
            width: parent.width - control.width - checkRow.spacing
            spacing: Theme.paddingSmall

            Item {
                width: parent.width
                height: Math.max(
                            title.implicitHeight,
                            childBadge.height,
                            content.controlSize
                        )

                Text {
                    id: title
                    anchors.left: parent.left
                    anchors.right: childBadge.visible ? childBadge.left : parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    text: content.nodeData && content.nodeData.title
                          ? content.nodeData.title : ""
                    textFormat: Text.PlainText
                    font.pixelSize: Theme.fontSizeLarge
                    clip: true
                    wrapMode: Text.Wrap
                    color: content.isChecked ? Theme.secondaryColor : Theme.highlightColor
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
                id: descriptionContainer
                width: parent.width
                visible: description.text.length > 0
                height: visible
                        ? description.implicitHeight + Theme.pixelRatio * 2
                        : 0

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

                SharedRowContent.NodeDescription {
                    id: description
                    anchors.top: parent.top
                    anchors.topMargin: Theme.pixelRatio * 2
                    nodeData: content.nodeData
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

    RemorseItem {
        id: deleteRemorse
    }
}
