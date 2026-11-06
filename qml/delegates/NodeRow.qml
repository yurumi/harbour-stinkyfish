import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry
import "row-content"

ListItem {
    id: row

    property var nodeData: null
    readonly property var typeDefinition: NodeTypeRegistry.definitionForType(
                                               nodeData ? nodeData.type : "")
    readonly property bool canEdit: typeDefinition && typeDefinition.editPage !== undefined
    property string actionError: ""
    signal openRequested()
    signal deleteRequested()

    contentHeight: contentColumn.implicitHeight + Theme.paddingMedium * 2
    onClicked: row.openRequested()

    menu: ContextMenu {
        hasContent: true

        MenuItem {
            text: qsTr("Edit")
            visible: row.canEdit
            onClicked: pageStack.push(
                           Qt.resolvedUrl("../pages/" + row.typeDefinition.editPage),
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

    function contentComponentForType(nodeType) {
        if (nodeType === "NOTE") {
            return noteContentComponent
        }
        if (nodeType === "TODO") {
            return todoContentComponent
        }
        if (nodeType === "CALC") {
            return calcContentComponent
        }
        return unknownContentComponent
    }

    Component {
        id: noteContentComponent
        NoteRowContent { nodeData: row.nodeData }
    }

    Component {
        id: todoContentComponent
        TodoRowContent { nodeData: row.nodeData }
    }

    Component {
        id: calcContentComponent
        CalcRowContent { nodeData: row.nodeData }
    }

    Component {
        id: unknownContentComponent
        UnknownRowContent { nodeData: row.nodeData }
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
            sourceComponent: row.contentComponentForType(row.nodeData ? row.nodeData.type : "")
            height: item ? item.implicitHeight : 0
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
