import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

Page {
    id: nodeTypeFilterPage

    property var searchPage: null

    SilicaFlickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: contentColumn.height

        Column {
            id: contentColumn
            width: parent.width

            PageHeader {
                title: qsTr("Node types")
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - Theme.horizontalPageMargin * 2
                wrapMode: Text.WordWrap
                text: qsTr("Select one or more node types.")
            }

            Grid {
                id: nodeTypeGrid
                width: parent.width
                columns: 2
                spacing: Theme.paddingSmall

                Repeater {
                    model: NodeTypeRegistry.nodeTypeDefinitions

                    delegate: Button {
                        width: (nodeTypeGrid.width - nodeTypeGrid.spacing)
                               / nodeTypeGrid.columns
                        text: modelData.label
                        highlighted: nodeTypeFilterPage.searchPage
                                     && nodeTypeFilterPage.searchPage.selectedNodeTypes.indexOf(
                                         modelData.type
                                     ) !== -1
                        onClicked: nodeTypeFilterPage.searchPage.toggleNodeType(modelData.type)
                    }
                }
            }
        }

        VerticalScrollDecorator { }
    }
}
