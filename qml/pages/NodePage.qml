import QtQuick 2.0
import Sailfish.Silica 1.0

import "../delegates"

Page {
    id: nodePage

    property int parentNodeId: -1
    property var pageNodes: []
    property int viewRequestId: 0
    property int metadataRequestId: 0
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
        })
    }

    Component.onCompleted: {
        refreshParentMetadata()
        refreshView()
    }

    onStatusChanged: {
        if (status === PageStatus.Activating) {
            refreshParentMetadata()
            refreshView()
        }
    }

    SilicaListView {
        id: nodeList
        anchors.fill: parent
        model: nodePage.pageNodes
        spacing: Theme.paddingMedium
        clip: true

        PullDownMenu {
            MenuItem {
                text: qsTr("Settings")
                onClicked: pageStack.push(Qt.resolvedUrl("SettingsPage.qml"))
            }

            MenuItem {
                text: qsTr("Add node")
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
            nodeData: modelData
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
}
