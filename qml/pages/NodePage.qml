import QtQuick 2.0
import Sailfish.Silica 1.0

import "../components"
import "../delegates"

Page {
    id: nodePage

    property int parentNodeId: -1
    property var pageNodes: []
    property var selectedNodeIds: []
    property int viewRequestId: 0
    property int metadataRequestId: 0
    property int pendingVisibleNodeId: -1
    property string parentTitle: parentNodeId <= 0 ? "Home" : ""
    property string parentDescription: ""

    function refreshParentMetadata() {
        var requestId = ++metadataRequestId
        var requestedParentId = parentNodeId
        if (requestedParentId <= 0) {
            parentTitle = "Home"
            parentDescription = ""
            return
        }

        appWindow.nodeById(requestedParentId, function (parentNode) {
            if (requestId !== metadataRequestId || requestedParentId !== parentNodeId) {
                return
            }
            parentTitle = parentNode && parentNode.title ? parentNode.title : ""
            parentDescription = parentNode && parentNode.description ? parentNode.description : ""
        })
    }

    function refreshView() {
        var requestId = ++viewRequestId
        var requestedParentId = parentNodeId
        appWindow.childrenOf(requestedParentId, function (childNodes) {
            if (requestId !== viewRequestId || requestedParentId !== parentNodeId) {
                return
            }
            // Keep the model instance when returning to an unchanged page.
            if (JSON.stringify(pageNodes) !== JSON.stringify(childNodes)) {
                pageNodes = childNodes
            }
            if (pendingVisibleNodeId > 0) {
                for (var index = 0; index < pageNodes.length; index++) {
                    if (pageNodes[index].id === pendingVisibleNodeId) {
                        nodeList.forceLayout()
                        var nodeItem = visibleNodeItem(pendingVisibleNodeId)
                        if (!isNodeFullyVisible(nodeItem)) {
                            nodeList.positionViewAtIndex(index, ListView.Contain)
                        }
                        break
                    }
                }
                pendingVisibleNodeId = -1
            }
        })
    }

    function visibleNodeItem(nodeId) {
        var visibleItems = nodeList.contentItem.children
        for (var index = 0; index < visibleItems.length; index++) {
            var item = visibleItems[index]
            if (item.nodeData && item.nodeData.id === nodeId) {
                return item
            }
        }
        return null
    }

    function isNodeFullyVisible(nodeItem) {
        if (!nodeItem) {
            return false
        }
        var nodeY = nodeItem.mapToItem(nodeList, 0, 0).y
        return nodeY >= 0 && nodeY + nodeItem.height <= nodeList.height
    }

    function toggleNodeSelection(nodeId) {
        var updatedSelection = selectedNodeIds.slice()
        var selectedIndex = updatedSelection.indexOf(nodeId)
        if (selectedIndex === -1) {
            updatedSelection.push(nodeId)
        } else {
            updatedSelection.splice(selectedIndex, 1)
        }
        selectedNodeIds = updatedSelection
    }

    function selectNodeInSelectionMode(nodeId) {
        selectedNodeIds = [nodeId]
        appWindow.state = "SELECT"
    }

    function canMoveSelection(direction) {
        if (selectedNodeIds.length === 0) {
            return false
        }
        var selectedIndexes = []
        for (var index = 0; index < pageNodes.length; index++) {
            if (selectedNodeIds.indexOf(pageNodes[index].id) !== -1) {
                selectedIndexes.push(index)
            }
        }
        if (selectedIndexes.length === 0) {
            return false
        }
        if (direction === "up" || direction === "top") {
            return selectedIndexes[0] > 0
        }
        return selectedIndexes[selectedIndexes.length - 1] < pageNodes.length - 1
    }

    function moveSelectedNodes(direction) {
        var visibleNodeId = selectedNodeIds.length > 0 ? selectedNodeIds[0] : -1
        for (var index = 0; index < pageNodes.length; index++) {
            if (selectedNodeIds.indexOf(pageNodes[index].id) !== -1) {
                var nodeItem = visibleNodeItem(pageNodes[index].id)
                if (nodeItem) {
                    visibleNodeId = pageNodes[index].id
                    break
                }
            }
        }
        var result = appWindow.moveNodesInDirection(selectedNodeIds, direction)
        if (result && result.success === true) {
            if (result.changed) {
                pendingVisibleNodeId = visibleNodeId
                refreshView()
            }
        } else {
            Notices.show(qsTr("Reorder failed: %1").arg(
                             result && result.error ? result.error : qsTr("Unknown error")
                         ))
        }
    }

    function stageSelectedNodesForCut() {
        if (selectedNodeIds.length === 0) {
            return
        }
        var selectedIds = []
        for (var index = 0; index < pageNodes.length; index++) {
            var nodeId = pageNodes[index].id
            if (selectedNodeIds.indexOf(nodeId) !== -1) {
                selectedIds.push(nodeId)
            }
        }
        if (selectedIds.length === 0) {
            return
        }
        appWindow.pendingCutNodeIds = selectedIds
        selectedNodeIds = []
        appWindow.state = "CUT_PENDING"
    }

    function pastePendingCut() {
        if (appWindow.pendingCutNodeIds.length === 0) {
            return
        }
        var result = appWindow.transferNodesToParent(
                    appWindow.pendingCutNodeIds,
                    parentNodeId
                )
        if (result && result.success === true) {
            appWindow.pendingCutNodeIds = []
            appWindow.state = "VIEW"
            refreshView()
        } else {
            Notices.show(qsTr("Paste failed: %1").arg(
                             result && result.error ? result.error : qsTr("Unknown error")
                         ))
        }
    }

    function cancelPendingCut() {
        appWindow.pendingCutNodeIds = []
        appWindow.state = "VIEW"
    }

    function exitSelectionMode() {
        appWindow.state = "VIEW"
        selectedNodeIds = []
    }

    Component.onCompleted: {
        refreshParentMetadata()
        refreshView()
    }

    onStatusChanged: {
        if (status === PageStatus.Activating) {
            refreshParentMetadata()
            refreshView()
        } else if (status === PageStatus.Deactivating && appWindow.state === "SELECT") {
            exitSelectionMode()
        }
    }

    SilicaListView {
        id: nodeList
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.topMargin: 0
        anchors.bottomMargin: 0
        model: nodePage.pageNodes
        spacing: Theme.paddingMedium
        clip: true

        PullDownMenu {
            MenuItem {
                text: qsTr("Settings")
                visible: appWindow.state === "VIEW"
                onClicked: pageStack.push(Qt.resolvedUrl("SettingsPage.qml"))
            }

            MenuItem {
                text: qsTr("Search")
                visible: appWindow.state === "VIEW"
                onClicked: pageStack.push(Qt.resolvedUrl("NodeSearchPage.qml"), {
                    "anchorNodeId": nodePage.parentNodeId
                })
            }

            MenuItem {
                text: qsTr("Add node")
                visible: appWindow.state === "VIEW"
                onClicked: pageStack.push(Qt.resolvedUrl("AddNodePage.qml"), {
                    "parentNodeId": nodePage.parentNodeId
                })
            }
        }

        PushUpMenu {
            id: nodeActionsPushUpMenu

            MenuItem {
                text: qsTr("Add node")
                visible: appWindow.state === "VIEW"
                onClicked: pageStack.push(Qt.resolvedUrl("AddNodePage.qml"), {
                    "parentNodeId": nodePage.parentNodeId
                })
            }

            MenuItem {
                text: qsTr("Selection Mode")
                visible: appWindow.state === "VIEW"
                onClicked: appWindow.state = "SELECT"
            }

        }

        header: PageHeader {
            width: nodeList.width
            title: nodePage.parentTitle
            description: nodePage.parentDescription
        }

        footer: Item {
            width: nodeList.width
            height: Theme.paddingLarge
        }

        delegate: NodeRow {
            width: nodeList.width
            nodeData: modelData
            selectionMode: appWindow.state === "SELECT"
            isStagedForCut: appWindow.pendingCutNodeIds.indexOf(nodeData.id) !== -1
            cutPendingMode: appWindow.state === "CUT_PENDING"
            selected: nodePage.selectedNodeIds.indexOf(nodeData.id) !== -1
            onSelectionToggleRequested: nodePage.toggleNodeSelection(nodeData.id)
            onSelectionModeRequested: nodePage.selectNodeInSelectionMode(nodeData.id)
            onOpenRequested: {
                pageStack.push(Qt.resolvedUrl("NodePage.qml"), {
                    "parentNodeId": nodeData.id
                }, PageStackAction.Immediate)
            }
            onDeleteRequested: {
                var result = appWindow.deleteNodes(nodeData.id)
                if (result && result.success === true) {
                    nodePage.refreshView()
                } else {
                    actionError = qsTr("Delete failed: %1").arg(
                                result && result.error ? result.error : qsTr("Unknown error")
                            )
                }
            }
        }

        ViewPlaceholder {
            enabled: nodeList.count === 0
            text: qsTr("Pull down to add items.")
        }

        VerticalScrollDecorator { }
    }

    MoveActionsOverlay {
        id: moveActionsOverlay
        isSelectionModeActive: appWindow.state === "SELECT"
        isCutPending: appWindow.state === "CUT_PENDING"
        cutEnabled: nodePage.selectedNodeIds.length > 0
        cancelEnabled: appWindow.pendingCutNodeIds.length > 0
        moveTopEnabled: nodePage.canMoveSelection("top")
        moveUpEnabled: nodePage.canMoveSelection("up")
        moveDownEnabled: nodePage.canMoveSelection("down")
        moveBottomEnabled: nodePage.canMoveSelection("bottom")
        onMoveRequested: nodePage.moveSelectedNodes(direction)
        onCutRequested: nodePage.stageSelectedNodesForCut()
        onPasteRequested: nodePage.pastePendingCut()
        onCancelRequested: nodePage.cancelPendingCut()
        onDismissed: {
            if (appWindow.state === "CUT_PENDING") {
                nodePage.cancelPendingCut()
            } else {
                nodePage.exitSelectionMode()
            }
        }
    }

    Rectangle {
        id: selectionCountBadge
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: Theme.paddingMedium
        anchors.leftMargin: Theme.paddingMedium
        width: selectionCountLabel.implicitWidth + Theme.paddingMedium * 2
        height: selectionCountLabel.implicitHeight + Theme.paddingSmall * 2
        radius: Theme.paddingSmall
        color: Theme.rgba(Theme.overlayBackgroundColor, 0.72)
        visible: appWindow.state === "SELECT" || appWindow.state === "CUT_PENDING"
        z: 2

        Label {
            id: selectionCountLabel
            anchors.centerIn: parent
            text: appWindow.state === "CUT_PENDING"
                  ? qsTr("%1 cut").arg(appWindow.pendingCutNodeIds.length)
                  : qsTr("%1 selected").arg(nodePage.selectedNodeIds.length)
            color: Theme.primaryColor
        }
    }
}
