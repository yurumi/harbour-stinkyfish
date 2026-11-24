import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: checkForm

    readonly property bool isValid: true
    property var typeDefaults: ({
        'auto_delete_default': true,
        'move_to_end_default': true
    })

    width: parent ? parent.width : 0
    spacing: Theme.paddingLarge

    function loadNodeData(nodeData) {
        if (!nodeData || nodeData.type !== 'CHECK') {
            return
        }
        var payload = nodeData.payload ? nodeData.payload : ({})
        autoDeleteSwitch.checked = typeof payload.auto_delete === 'boolean'
                ? payload.auto_delete : typeDefaults.auto_delete_default
        moveToEndSwitch.checked = typeof payload.move_to_end === 'boolean'
                ? payload.move_to_end : typeDefaults.move_to_end_default
    }

    function loadDefaults() {
        var result = appWindow.readNodeTypeSettings('CHECK')
        if (!result || result.success !== true) {
            Notices.show(result && result.error ? result.error : qsTr('Settings unavailable'))
            return {
                'auto_delete_default': autoDeleteSwitch.checked,
                'move_to_end_default': moveToEndSwitch.checked
            }
        }
        if (result.warning) {
            Notices.show(result.warning)
        }
        return result.settings
    }

    Component.onCompleted: {
        typeDefaults = loadDefaults()
        autoDeleteSwitch.checked = typeDefaults.auto_delete_default
        moveToEndSwitch.checked = typeDefaults.move_to_end_default
    }

    function createNode(parentNodeId, title, description) {
        return appWindow.createCheck(
                    parentNodeId,
                    title,
                    description,
                    autoDeleteSwitch.checked,
                    moveToEndSwitch.checked
                )
    }

    function updateNode(nodeId, nodeData, title, description) {
        return appWindow.updateCheck(
                    nodeId,
                    title,
                    description,
                    autoDeleteSwitch.checked,
                    moveToEndSwitch.checked
                )
    }

    TextSwitch {
        id: autoDeleteSwitch
        text: qsTr('Delete when checked')
        description: qsTr('Delete this CHECK and its children after the undo period.')
        checked: checkForm.typeDefaults.auto_delete_default
    }

    TextSwitch {
        id: moveToEndSwitch
        text: qsTr('Move to end when checked')
        description: qsTr('Move this CHECK to the end of its sibling list when checked.')
        checked: checkForm.typeDefaults.move_to_end_default
    }
}
