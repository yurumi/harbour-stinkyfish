import QtQuick 2.0
import Sailfish.Silica 1.0

import "../../components"

Column {
    id: content

    property var nodeData: null
    property string actionError: ""
    property bool selectionMode: false
    property bool actionPendingMode: false
    property var manualProgress: null
    readonly property var payload: nodeData && nodeData.payload ? nodeData.payload : ({})
    readonly property string descriptionText: (
        nodeData && nodeData.description ? nodeData.description : ""
    )
    readonly property bool isAutomatic: payload.progress_mode === 1
                                        || (nodeData && nodeData.mode === 1)
    readonly property int deleteRemorseTimeout: 2000
    readonly property real progress: {
        if (manualProgress !== null) {
            return manualProgress / 100
        }
        if (payload.progress_mode === 1 && typeof payload.progress === "number"
                && isFinite(payload.progress)) {
            return payload.progress / 100
        }
        if (typeof payload.status === "number" && isFinite(payload.status)) {
            return payload.status / 100
        }
        return 0
    }
    readonly property int progressStep: 25

    signal deleteRequested()
    signal refreshRequested()

    onNodeDataChanged: manualProgress = null

    function nextManualProgress() {
        var current = manualProgress !== null
                ? manualProgress
                : (typeof payload.status === "number" && isFinite(payload.status)
                   ? payload.status : 0)
        return current % progressStep === 0
                ? (current >= 100 ? 0 : current + progressStep)
                : Math.ceil(current / progressStep) * progressStep
    }

    function activateProgressControl() {
        if (!nodeData) {
            return
        }
        if (progress >= 1) {
            deleteRemorse.execute(
                content,
                qsTr("Deleting"),
                function() { content.deleteRequested() },
                deleteRemorseTimeout
            )
            return
        }
        if (isAutomatic) {
            return
        }

        var next = nextManualProgress()
        var result = appWindow.updateTodo(
                    nodeData.id,
                    nodeData.title,
                    nodeData.description,
                    next,
                    nodeData.mode
                )
        if (!result || result.success !== true) {
            showProgressUpdateError(result)
            return
        }
        actionError = ""
        manualProgress = next
    }

    function resetProgressAfterCanceledDeletion() {
        if (!nodeData) {
            return
        }
        if (isAutomatic) {
            actionError = ""
            manualProgress = null
            refreshRequested()
            return
        }

        var result = appWindow.updateTodo(
                    nodeData.id,
                    nodeData.title,
                    nodeData.description,
                    0,
                    nodeData.mode
                )
        if (!result || result.success !== true) {
            showProgressUpdateError(result)
            return
        }

        actionError = ""
        manualProgress = 0
        refreshRequested()
    }

    function showProgressUpdateError(result) {
        var error = result && result.error ? result.error : qsTr("Unknown error")
        actionError = qsTr("Progress update failed: %1").arg(error)
    }

    width: parent ? parent.width : 0
    spacing: actionError.length > 0 ? Theme.paddingSmall : 0

    Row {
        id: todoContent
        width: parent.width
        height: Math.max(details.implicitHeight, progressSize)
        spacing: Theme.paddingLarge

        readonly property int progressSize: 100 * Theme.pixelRatio

        Item {
            width: todoContent.progressSize
            height: todoContent.height

            ProgressCircle {
                id: progressCircle
                anchors.fill: parent
                anchors.margins: Theme.paddingMedium
                progressColor: Theme.highlightColor
                backgroundColor: Theme.highlightDimmerColor
                value: content.progress
            }

            MouseArea {
                anchors.fill: progressCircle
                enabled: !content.selectionMode && !content.actionPendingMode
                         && (!content.isAutomatic || content.progress >= 1)
                propagateComposedEvents: false
                onPressed: mouse.accepted = true
                onClicked: {
                    content.activateProgressControl()
                }
            }

            Label {
                anchors.centerIn: parent
                visible: content.isAutomatic && content.progress < 1
                text: "A"
                font.pixelSize: Theme.fontSizeMedium
                font.bold: true
                color: Theme.primaryColor
            }

            CompletionIndicator {
                anchors.fill: parent
                progress: content.progress
                progressReady: content.nodeData !== null
            }

        }

        Column {
            id: details
            width: parent.width - todoContent.progressSize - todoContent.spacing
            spacing: 0

            Item {
                width: parent.width
                height: Math.max(title.implicitHeight, todoContent.progressSize, childBadge.height)

                Text {
                    id: title
                    anchors.left: parent.left
                    anchors.right: childBadge.visible ? childBadge.left : parent.right
                    anchors.verticalCenter: parent.verticalCenter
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
                id: descriptionContainer
                width: parent.width
                visible: content.descriptionText.length > 0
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
                    text: content.descriptionText
                    font.pixelSize: Theme.fontSizeSmall
                    clip: true
                    wrapMode: Text.Wrap
                    color: Theme.secondaryHighlightColor
                }
            }
        }
    }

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

    RemorseItem {
        id: deleteRemorse
        onCanceled: content.resetProgressAfterCanceledDeletion()
    }
}
