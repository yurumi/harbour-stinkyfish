import QtQuick 2.0
import Sailfish.Silica 1.0

import "row-content"

Page {
    id: page

    property int parentNodeId: 0
    property var nodeSource
    property var pageNodes: nodeSource ? nodeSource.childrenOf(parentNodeId) : []
    property string parentTitle: parentNodeId === 0
                                 ? "ListView prototype"
                                 : (nodeSource ? nodeSource.titleForNode(parentNodeId) : "Node")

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
        NoteRowContent { }
    }

    Component {
        id: todoContentComponent
        TodoRowContent { }
    }

    Component {
        id: calcContentComponent
        CalcRowContent { }
    }

    Component {
        id: unknownContentComponent
        UnknownRowContent { }
    }

    SilicaListView {
        id: listView
        anchors.fill: parent
        model: page.pageNodes
        spacing: Theme.paddingSmall
        clip: true

        header: PageHeader {
            width: listView.width
            title: page.parentTitle
            description: page.parentNodeId === 0
                         ? "Mixed NOTE / TODO / CALC / fallback rows"
                         : "Direct children of this node"
        }

        delegate: PrototypeRow {
            width: listView.width
            nodeData: modelData
            contentComponent: page.contentComponentForType(modelData.type)
            onOpenRequested: {
                pageStack.push(Qt.resolvedUrl("PrototypePage.qml"), {
                    "parentNodeId": nodeData.id,
                    "nodeSource": page.nodeSource
                })
            }
        }

        VerticalScrollDecorator { }
    }
}
