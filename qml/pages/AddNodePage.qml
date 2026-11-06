import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

Page {
    id: addNodePage

    property int parentNodeId: -1
    property var availableNodeTypes: NodeTypeRegistry.nodeTypeDefinitions

    SilicaListView {
        anchors.fill: parent
        model: addNodePage.availableNodeTypes

        header: PageHeader {
            title: qsTr("Add node")
        }

        delegate: ListItem {
            width: parent.width
            contentHeight: Theme.itemSizeMedium

            Label {
                anchors.verticalCenter: parent.verticalCenter
                x: Theme.horizontalPageMargin
                text: modelData.label
                color: parent.highlighted ? Theme.highlightColor : Theme.primaryColor
            }

            onClicked: pageStack.push(
                           Qt.resolvedUrl(modelData.createPage),
                           { "parentNodeId": addNodePage.parentNodeId }
                       )
        }

        VerticalScrollDecorator { }
    }
}
