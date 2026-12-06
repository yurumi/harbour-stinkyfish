import QtQuick 2.0
import Sailfish.Silica 1.0

import "../components"
import "../delegates"

Page {
    id: nodePage

    property int parentNodeId: -1
    property var selectedNodeIds: []
    property int viewRequestId: 0
    property int metadataRequestId: 0
    property string pendingRevealDirection: ""
    property string revealDirection: ""
    property int revealPass: 0
    readonly property int maxRevealPasses: 3
    property string parentTitle: parentNodeId <= 0 ? "Home" : ""
    property string parentDescription: ""
    readonly property bool hasPendingActionDestination:
        appWindow.state === "ACTION_PENDING"
        && appWindow.pendingActionSourceParentId !== parentNodeId

    ListModel {
        id: pageNodeModel
        dynamicRoles: true
    }

    RemorsePopup {
        id: pendingActionDeleteRemorse
    }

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
            syncNodeList(childNodes)
            var isRevealPending = pendingRevealDirection.length > 0
            if (isRevealPending) {
                scheduleSelectionReveal()
            }
        })
    }

    function modelIndexForNodeId(nodeId) {
        for (var index = 0; index < pageNodeModel.count; index++) {
            if (pageNodeModel.get(index).nodeData.id === nodeId) {
                return index
            }
        }
        return -1
    }

    function syncNodeList(childNodes) {
        for (var targetIndex = 0; targetIndex < childNodes.length; targetIndex++) {
            var node = childNodes[targetIndex]
            var currentIndex = modelIndexForNodeId(node.id)
            if (currentIndex === -1) {
                pageNodeModel.insert(targetIndex, { "nodeData": node })
            } else {
                if (currentIndex !== targetIndex) {
                    pageNodeModel.move(currentIndex, targetIndex, 1)
                }
                if (JSON.stringify(pageNodeModel.get(targetIndex).nodeData)
                        !== JSON.stringify(node)) {
                    pageNodeModel.setProperty(targetIndex, "nodeData", node)
                }
            }
        }
        while (pageNodeModel.count > childNodes.length) {
            pageNodeModel.remove(pageNodeModel.count - 1)
        }
    }

    function selectedNodeIndexes() {
        var indexes = []
        for (var index = 0; index < pageNodeModel.count; index++) {
            if (selectedNodeIds.indexOf(pageNodeModel.get(index).nodeData.id) !== -1) {
                indexes.push(index)
            }
        }
        return indexes
    }

    function scheduleSelectionReveal() {
        revealDirection = pendingRevealDirection
        pendingRevealDirection = ""
        revealPass = 0
        revealCorrectionTimer.stop()
        revealTimer.restart()
    }

    function revealMovedSelection() {
        if (revealDirection.length === 0) {
            return
        }
        var indexes = selectedNodeIndexes()
        if (indexes.length === 0 || revealPass >= maxRevealPasses) {
            clearSelectionReveal()
            return
        }
        revealPass++

        if (revealDirection === "top" || revealDirection === "bottom") {
            animateRevealToEdge(revealDirection === "top")
            return
        }

        // Follow the edge in the movement direction: it leaves the viewport
        // first and must stay visible for the rest of the selection to follow.
        var index = revealDirection === "down" ? indexes[indexes.length - 1] : indexes[0]
        animateRevealToIndex(index)
    }

    function animateRevealToEdge(toBeginning) {
        nodeList.forceLayout()
        var startY = nodeList.contentY
        if (toBeginning) {
            nodeList.positionViewAtBeginning()
        } else {
            nodeList.positionViewAtEnd()
        }
        var targetY = nodeList.contentY
        nodeList.contentY = startY
        animateReveal(startY, targetY)
    }

    function animateRevealToIndex(index) {
        if (index < 0 || index >= nodeList.count) {
            return
        }

        // Ask the ListView for the final position, then animate to it. This
        // works for delegates that are not instantiated yet.
        nodeList.forceLayout()
        var startY = nodeList.contentY
        nodeList.positionViewAtIndex(index, ListView.Contain)
        var targetY = nodeList.contentY
        nodeList.contentY = startY
        animateReveal(startY, targetY)
    }

    function animateReveal(startY, targetY) {
        if (Math.abs(targetY - startY) < 1) {
            return
        }
        revealAnimation.stop()
        revealAnimation.from = startY
        revealAnimation.to = targetY
        revealAnimation.duration = Math.max(
                    180, Math.min(360, Math.abs(targetY - startY) * 0.5))
        revealAnimation.start()
        // Delegate heights are estimated until rows are instantiated. Recheck
        // once more after scrolling so a long move lands accurately.
        revealCorrectionTimer.restart()
    }

    function clearSelectionReveal() {
        revealDirection = ""
        pendingRevealDirection = ""
        revealTimer.stop()
        revealCorrectionTimer.stop()
        revealAnimation.stop()
    }

    function toggleNodeSelection(nodeId) {
        clearSelectionReveal()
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
        clearSelectionReveal()
        selectedNodeIds = [nodeId]
        appWindow.state = "SELECT"
    }

    function canMoveSelection(direction) {
        if (selectedNodeIds.length === 0) {
            return false
        }
        var selectedIndexes = selectedNodeIndexes()
        if (selectedIndexes.length === 0) {
            return false
        }
        if (direction === "up" || direction === "top") {
            return selectedIndexes[0] > 0
        }
        return selectedIndexes[selectedIndexes.length - 1] < pageNodeModel.count - 1
    }

    function moveSelectedNodes(direction) {
        var result = appWindow.moveNodesInDirection(selectedNodeIds, direction)
        if (result && result.success === true) {
            if (result.changed) {
                pendingRevealDirection = direction
                refreshView()
            }
        } else {
            Notices.show(qsTr("Reorder failed: %1").arg(
                             result && result.error ? result.error : qsTr("Unknown error")
                         ))
        }
    }

    function beginPendingActions() {
        clearSelectionReveal()
        var selectedIds = []
        for (var index = 0; index < pageNodeModel.count; index++) {
            var nodeId = pageNodeModel.get(index).nodeData.id
            if (selectedNodeIds.indexOf(nodeId) !== -1) {
                selectedIds.push(nodeId)
            }
        }
        if (appWindow.beginPendingActions(selectedIds, parentNodeId)) {
            selectedNodeIds = []
        }
    }

    function movePendingNodesToCurrentParent() {
        if (!nodePage.hasPendingActionDestination) {
            return
        }

        var result = appWindow.transferNodesToParent(
                    appWindow.pendingActionNodeIds,
                    nodePage.parentNodeId
                )
        if (result && result.success === true) {
            appWindow.clearPendingActions()
            refreshView()
        } else {
            Notices.show(qsTr("Move failed: %1").arg(
                             result && result.error ? result.error : qsTr("Unknown error")
                         ))
        }
    }

    function clonePendingNodesToCurrentParent() {
        if (!nodePage.hasPendingActionDestination) {
            return
        }

        var result = appWindow.cloneNodesToParent(
                    appWindow.pendingActionNodeIds,
                    nodePage.parentNodeId
                )
        if (result && result.success === true) {
            appWindow.clearPendingActions()
            refreshView()
        } else {
            Notices.show(qsTr("Clone failed: %1").arg(
                             result && result.error ? result.error : qsTr("Unknown error")
                         ))
        }
    }

    function deletePendingActionNodes() {
        if (appWindow.state !== "ACTION_PENDING"
                || appWindow.pendingActionNodeIds.length === 0) {
            return
        }

        var nodeIds = appWindow.pendingActionNodeIds.slice()
        pendingActionDeleteRemorse.execute(
                    qsTr("Deleting"),
                    function () {
                        var result = appWindow.deleteNodes(nodeIds)
                        if (result && result.success === true) {
                            appWindow.clearPendingActions()
                            refreshView()
                        } else {
                            Notices.show(qsTr("Delete failed: %1").arg(
                                             result && result.error
                                             ? result.error : qsTr("Unknown error")
                                         ))
                        }
                    }
                )
    }

    function exitSelectionMode() {
        clearSelectionReveal()
        appWindow.state = "VIEW"
        selectedNodeIds = []
    }

    function cancelPendingActions() {
        if (appWindow.state !== "ACTION_PENDING") {
            return
        }

        var restoreSelection = appWindow.pendingActionSourceParentId === parentNodeId
        var pendingNodeIds = appWindow.pendingActionNodeIds.slice()
        appWindow.clearPendingActions()
        if (restoreSelection) {
            selectedNodeIds = pendingNodeIds
            appWindow.state = "SELECT"
        }
    }

    Component.onCompleted: {
        refreshParentMetadata()
        refreshView()
    }

    onStatusChanged: {
        if (status === PageStatus.Activating) {
            refreshParentMetadata()
            refreshView()
        } else if (status === PageStatus.Deactivating) {
            clearSelectionReveal()
            if (appWindow.state === "SELECT") {
                exitSelectionMode()
            }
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
        model: pageNodeModel
        spacing: Theme.paddingMedium
        clip: true

        onMovementStarted: nodePage.clearSelectionReveal()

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
                    "anchorNodeId": nodePage.parentNodeId,
                    "launchNodePage": nodePage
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
            nodeData: model.nodeData
            parentTitle: nodePage.parentTitle
            selectionMode: appWindow.state === "SELECT"
            actionPendingMode: appWindow.state === "ACTION_PENDING"
            isPendingActionNode:
                appWindow.pendingActionNodeIds.indexOf(nodeData.id) !== -1
            selected: nodePage.selectedNodeIds.indexOf(nodeData.id) !== -1
            onSelectionToggleRequested: nodePage.toggleNodeSelection(nodeData.id)
            onSelectionModeRequested: nodePage.selectNodeInSelectionMode(nodeData.id)
            onOpenRequested: {
                pageStack.push(Qt.resolvedUrl("NodePage.qml"), {
                    "parentNodeId": nodeData.id
                }, PageStackAction.Immediate)
            }
            onDeleteRequested: {
                var result = appWindow.deleteNodes(nodeId)
                if (result && result.success === true) {
                    nodePage.refreshView()
                } else {
                    actionError = qsTr("Delete failed: %1").arg(
                                result && result.error ? result.error : qsTr("Unknown error")
                    )
                }
            }
            onRefreshRequested: nodePage.refreshView()
        }

        ViewPlaceholder {
            enabled: nodeList.count === 0
            text: qsTr("Pull down to add items.")
        }

        VerticalScrollDecorator { }
    }

    Timer {
        id: revealTimer
        interval: 1
        repeat: false
        onTriggered: nodePage.revealMovedSelection()
    }

    Timer {
        id: revealCorrectionTimer
        interval: revealAnimation.duration + 30
        repeat: false
        onTriggered: revealTimer.restart()
    }

    NumberAnimation {
        id: revealAnimation
        target: nodeList
        property: "contentY"
        duration: 260
        easing.type: Easing.OutCubic
    }

    MoveActionsOverlay {
        id: moveActionsOverlay
        isSelectionModeActive: appWindow.state === "SELECT"
        isActionPending: appWindow.state === "ACTION_PENDING"
        hasActionDestination: nodePage.hasPendingActionDestination
        selectionCount: appWindow.state === "ACTION_PENDING"
                        ? appWindow.pendingActionNodeIds.length
                        : nodePage.selectedNodeIds.length
        moveTopEnabled: nodePage.canMoveSelection("top")
        moveUpEnabled: nodePage.canMoveSelection("up")
        moveDownEnabled: nodePage.canMoveSelection("down")
        moveBottomEnabled: nodePage.canMoveSelection("bottom")
        onMoveRequested: nodePage.moveSelectedNodes(direction)
        onOperationsRequested: nodePage.beginPendingActions()
        onMoveHereRequested: nodePage.movePendingNodesToCurrentParent()
        onCloneHereRequested: nodePage.clonePendingNodesToCurrentParent()
        onDeleteRequested: nodePage.deletePendingActionNodes()
        onCancelRequested: {
            nodePage.cancelPendingActions()
        }
        onDismissed: {
            if (appWindow.state === "ACTION_PENDING") {
                appWindow.clearPendingActions()
            } else {
                nodePage.exitSelectionMode()
            }
        }
    }

}
