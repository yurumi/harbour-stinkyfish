import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

ListItem {
    id: row

    property var nodeData: null
    readonly property var typeDefinition: NodeTypeRegistry.definitionForType(
                                               nodeData ? nodeData.type : "")
    readonly property bool canEdit: typeDefinition !== null && typeDefinition.formComponent !== undefined
    property string actionError: ""
    signal openRequested()
    signal deleteRequested()

    contentHeight: contentColumn.implicitHeight + Theme.paddingMedium * 2
    onClicked: row.openRequested()
    onNodeDataChanged: {
        if (typedContent.item) {
            typedContent.item.nodeData = nodeData
        }
    }

    menu: ContextMenu {
        hasContent: true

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
            onClicked: deleteRemorse.execute(row, qsTr("Deleting"), function() {
                row.actionError = ""
                row.deleteRequested()
            })
        }
    }

    RemorseItem {
        id: deleteRemorse
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.rgba(Theme.highlightBackgroundColor, 0.1)
    }

    Column {
        id: contentColumn
        x: Theme.paddingLarge
        y: Theme.paddingMedium
        width: row.width - Theme.paddingLarge * 2
        spacing: Theme.paddingSmall

        Label {
            id: title
            width: parent.width
            text: row.nodeData && row.nodeData.title ? row.nodeData.title : ""
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            font.pixelSize: Theme.fontSizeLarge
            color: Theme.highlightColor
        }

        Loader {
            id: typedContent
            width: parent.width
            source: Qt.resolvedUrl(
                        "row-content/"
                        + NodeTypeRegistry.rowContentComponentForType(
                            row.nodeData ? row.nodeData.type : ""
                        )
                    )
            height: item ? item.implicitHeight : 0
            onLoaded: {
                if (item) {
                    item.nodeData = row.nodeData
                }
            }
        }

        Label {
            id: numChildrenLabel
            width: parent.width
            text: row.nodeData
                  ? (row.nodeData.num_children === 1
                     ? qsTr("1 child")
                     : qsTr("%1 children").arg(row.nodeData.num_children))
                  : ""
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            font.pixelSize: Theme.fontSizeSmall
            color: Theme.secondaryColor
        }

        Label {
            width: parent.width
            visible: row.actionError.length > 0
            text: row.actionError
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            font.pixelSize: Theme.fontSizeSmall
            color: Theme.highlightColor
        }
    }
}
