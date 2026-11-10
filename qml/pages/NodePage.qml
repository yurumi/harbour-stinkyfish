import QtQuick 2.0
import Sailfish.Silica 1.0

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
        anchors.topMargin: Math.max(selectionTopPanel.visibleSize, pendingCutPanel.visibleSize)
        anchors.bottomMargin: selectionBottomPanel.visibleSize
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
                text: qsTr("Selection Mode")
                visible: appWindow.state === "VIEW"
                onClicked: appWindow.state = "SELECT"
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
                var result = appWindow.deleteNode(nodeData.id)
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

    DockedPanel {
        id: pendingCutPanel
        width: parent.width
        height: Theme.itemSizeLarge
        dock: Dock.Top
        open: appWindow.state === "CUT_PENDING"

        Row {
            anchors.fill: parent
            anchors.leftMargin: Theme.paddingMedium
            anchors.rightMargin: Theme.paddingMedium

            Label {
                width: parent.width * 0.45
                height: parent.height
                verticalAlignment: Text.AlignVCenter
                text: qsTr("%1 cut").arg(appWindow.pendingCutNodeIds.length)
                truncationMode: TruncationMode.Fade
            }

            Button {
                width: parent.width * 0.3
                text: ""
                icon.source: "image://theme/icon-m-clipboard"
                Accessible.name: qsTr("Paste")
                enabled: appWindow.pendingCutNodeIds.length > 0
                onClicked: nodePage.pastePendingCut()
            }

            Button {
                width: parent.width * 0.25
                text: ""
                icon.source: "image://theme/icon-m-cancel"
                Accessible.name: qsTr("Cancel")
                onClicked: nodePage.cancelPendingCut()
            }
        }
    }

    DockedPanel {
        id: selectionTopPanel
        width: parent.width
        height: Theme.itemSizeLarge
        dock: Dock.Top

        function syncToSelectionMode() {
            open = appWindow.state === "SELECT"
        }

        Component.onCompleted: syncToSelectionMode()

        Connections {
            target: appWindow
            onStateChanged: selectionTopPanel.syncToSelectionMode()
        }

        onOpenChanged: {
            if (!open && appWindow.state === "SELECT") {
                nodePage.exitSelectionMode()
            }
        }

        Row {
            anchors.fill: parent
            anchors.leftMargin: Theme.paddingMedium
            anchors.rightMargin: Theme.paddingMedium

            Label {
                width: parent.width * 0.55
                height: parent.height
                verticalAlignment: Text.AlignVCenter
                text: qsTr("%1 selected").arg(nodePage.selectedNodeIds.length)
                truncationMode: TruncationMode.Fade
            }

            Button {
                width: parent.width * 0.45
                text: ""
                icon.source: "image://theme/icon-m-edit-selected"
                Accessible.name: qsTr("Cut")
                enabled: nodePage.selectedNodeIds.length > 0
                onClicked: nodePage.stageSelectedNodesForCut()
            }
        }
    }

    DockedPanel {
        id: selectionBottomPanel
        width: parent.width
        height: Theme.itemSizeLarge
                + Theme.paddingMedium
        dock: Dock.Bottom

        function syncToSelectionMode() {
            open = appWindow.state === "SELECT"
        }

        Component.onCompleted: syncToSelectionMode()

        Connections {
            target: appWindow
            onStateChanged: selectionBottomPanel.syncToSelectionMode()
        }

        onOpenChanged: {
            if (!open && appWindow.state === "SELECT") {
                nodePage.exitSelectionMode()
            }
        }

        Row {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: Theme.itemSizeLarge

            Button {
                width: parent.width / 4
                text: ""
                icon.source: "image://theme/icon-m-page-up"
                Accessible.name: qsTr("Top")
                enabled: nodePage.canMoveSelection("top")
                onClicked: nodePage.moveSelectedNodes("top")
            }
            Button {
                width: parent.width / 4
                text: ""
                icon.source: "image://theme/icon-m-up"
                Accessible.name: qsTr("Up")
                enabled: nodePage.canMoveSelection("up")
                onClicked: nodePage.moveSelectedNodes("up")
            }
            Button {
                width: parent.width / 4
                text: ""
                icon.source: "image://theme/icon-m-down"
                Accessible.name: qsTr("Down")
                enabled: nodePage.canMoveSelection("down")
                onClicked: nodePage.moveSelectedNodes("down")
            }
            Button {
                width: parent.width / 4
                text: ""
                icon.source: "image://theme/icon-m-page-down"
                Accessible.name: qsTr("Bottom")
                enabled: nodePage.canMoveSelection("bottom")
                onClicked: nodePage.moveSelectedNodes("bottom")
            }
        }
    }
}
