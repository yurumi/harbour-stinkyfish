import QtQuick 2.0
import Sailfish.Silica 1.0

ContextMenu {
    hasContent: appWindow.state === "VIEW"

    MenuItem {
        text: "Selection Mode"
        enabled: false
        onClicked: {
            appWindow.state = "SELECT"
            toggleSelection()
        }
    }
    MenuItem {
        text: "Edit"
        onClicked: {
            pageStack.push(Qt.resolvedUrl('../pages/AddItemPage.qml'), {
                'nodeId': baseNode.nodeId,
                'nodeData': {
                    'id': baseNode.nodeId,
                    'parent_id': baseNode.parentNodeId,
                    'position': baseNode.position,
                    'type': baseNode.type,
                    'title': baseNode.title,
                    'description': baseNode.description,
                    'priority': baseNode.priority,
                    'due_date': baseNode.due_date,
                    'mode': baseNode.mode
                },
                'parentPage': nodePage
            })
        }
    }
    MenuItem {
        text: "Delete"
        enabled: false
        onClicked: {
            listItem.showDeleteRemorseItem()
        }
    }
}
