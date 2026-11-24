import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: noteForm

    readonly property bool isValid: true

    width: parent ? parent.width : 0
    spacing: Theme.paddingLarge

    function loadNodeData(nodeData) {
        if (!nodeData || nodeData.type !== 'NOTE') {
            return
        }
        if (typeof nodeData.priority === 'number'
                && nodeData.priority >= 0
                && nodeData.priority <= 3) {
            priorityCombo.currentIndex = nodeData.priority
        }
    }

    function createNode(parentNodeId, title, description) {
        return appWindow.createNote(
                    parentNodeId,
                    title,
                    description,
                    priorityCombo.currentIndex
                )
    }

    function updateNode(nodeId, nodeData, title, description) {
        return appWindow.updateNote(
                    nodeId,
                    title,
                    description,
                    priorityCombo.currentIndex
                )
    }

    ComboBox {
        id: priorityCombo
        width: parent.width
        label: qsTr('Priority')
        currentIndex: 0

        menu: ContextMenu {
            MenuItem { text: qsTr('NO') }
            MenuItem { text: qsTr('LOW') }
            MenuItem { text: qsTr('MEDIUM') }
            MenuItem { text: qsTr('HIGH') }
        }
    }
}
