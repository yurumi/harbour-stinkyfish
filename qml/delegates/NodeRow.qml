import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

ListItem {
    id: row

    property var nodeData: null
    property string parentTitle: ""
    property bool selectionMode: false
    property bool actionPendingMode: false
    property bool selected: false
    property bool isPendingActionNode: false
    readonly property var typeDefinition: NodeTypeRegistry.definitionForType(
                                               nodeData ? nodeData.type : "")
    readonly property bool canEdit: typeDefinition !== null && typeDefinition.formComponent !== undefined
    property string actionError: ""
    signal openRequested()
    signal selectionToggleRequested()
    signal selectionModeRequested()
    signal deleteRequested(int nodeId)
    signal refreshRequested()

    function requestRemorseDelete(onCanceled, timeout) {
        var requestedNodeId = row.nodeData.id
        var deleteAction = function() {
            row.actionError = ""
            row.deleteRequested(requestedNodeId)
        }
        var remorseItem = timeout === undefined
                ? row.remorseDelete(deleteAction)
                : row.remorseDelete(deleteAction, timeout)
        if (onCanceled) {
            remorseItem.canceled.connect(onCanceled)
        }
    }

    contentHeight: rowContent.height + Theme.paddingMedium * 2
    opacity: row.isPendingActionNode ? 0.45 : 1.0
    openMenuOnPressAndHold: !row.actionPendingMode && !row.selectionMode
    onClicked: {
        if (row.isPendingActionNode) {
            return
        }
        if (row.selectionMode) {
            row.selectionToggleRequested()
        } else {
            row.openRequested()
        }
    }
    onNodeDataChanged: {
        if (rowContent.item) {
            rowContent.item.nodeData = nodeData
            rowContent.item.actionError = actionError
            rowContent.item.selectionMode = selectionMode
            rowContent.item.actionPendingMode = actionPendingMode
        }
    }
    onActionErrorChanged: {
        if (rowContent.item) {
            rowContent.item.actionError = actionError
        }
    }
    onSelectionModeChanged: {
        if (rowContent.item) {
            rowContent.item.selectionMode = selectionMode
        }
    }
    onActionPendingModeChanged: {
        if (rowContent.item) {
            rowContent.item.actionPendingMode = actionPendingMode
        }
    }

    menu: ContextMenu {
        hasContent: !row.actionPendingMode && !row.selectionMode

        MenuItem {
            text: qsTr("Select")
            onClicked: row.selectionModeRequested()
        }

        MenuItem {
            text: qsTr("Add node below")
            onClicked: pageStack.push(Qt.resolvedUrl("../pages/AddNodePage.qml"), {
                "parentNodeId": row.nodeData.parent_id,
                "parentNodeTitle": row.parentTitle,
                "insertAfterNodeId": row.nodeData.id,
                "showParentContext": true
            })
        }

        MenuItem {
            text: qsTr("Edit")
            visible: row.canEdit
            onClicked: pageStack.push(
                           Qt.resolvedUrl("../pages/EditNodePage.qml"),
                           {
                               "nodeId": row.nodeData.id,
                               "nodeData": row.nodeData
                           }
                       )
        }

        MenuItem {
            text: qsTr("Delete")
            onClicked: row.requestRemorseDelete()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: row.selected
               ? Theme.rgba(Theme.highlightBackgroundColor, 0.35)
               : Theme.rgba(Theme.highlightBackgroundColor, 0.1)
    }

    Loader {
        id: rowContent
        x: Theme.paddingLarge
        y: Theme.paddingMedium
        width: row.width - Theme.paddingLarge * 2
        height: item ? item.implicitHeight : 0
        source: Qt.resolvedUrl(
                    "../"
                    + NodeTypeRegistry.rowContentComponentForType(
                        row.nodeData ? row.nodeData.type : ""
                    )
                )

        onLoaded: {
            item.nodeData = row.nodeData
            item.actionError = row.actionError
            item.selectionMode = row.selectionMode
            item.actionPendingMode = row.actionPendingMode
        }
    }

    Connections {
        target: rowContent.item
        ignoreUnknownSignals: true
        onDeleteRequested: {
            var requestedContent = rowContent.item
            row.requestRemorseDelete(
                        function() { requestedContent.deletionCanceled() },
                        requestedContent.deleteRemorseTimeout
                    )
        }
        onRefreshRequested: row.refreshRequested()
    }
}
