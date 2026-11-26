import QtQuick 2.0
import Sailfish.Silica 1.0

import "CheckCompletionAction.js" as CheckCompletionAction

Column {
    id: checkForm

    readonly property bool isValid: true
    property var typeDefaults: ({
        'completion_action_default': CheckCompletionAction.DELETE
    })

    width: parent ? parent.width : 0
    spacing: Theme.paddingLarge

    function loadNodeData(nodeData) {
        if (!nodeData || nodeData.type !== 'CHECK') {
            return
        }
        var payload = nodeData.payload ? nodeData.payload : ({})
        var action = payload.completion_action
                ? payload.completion_action : typeDefaults.completion_action_default
        var actionIndex = CheckCompletionAction.indexOf(action)
        completionActionCombo.currentIndex = actionIndex >= 0
                ? actionIndex
                : CheckCompletionAction.indexOf(typeDefaults.completion_action_default)
    }

    function loadDefaults() {
        var result = appWindow.readNodeTypeSettings('CHECK')
        if (!result || result.success !== true) {
            Notices.show(result && result.error ? result.error : qsTr('Settings unavailable'))
            return {
                'completion_action_default': CheckCompletionAction.valueAt(
                    completionActionCombo.currentIndex
                )
            }
        }
        if (result.warning) {
            Notices.show(result.warning)
        }
        return result.settings
    }

    Component.onCompleted: {
        typeDefaults = loadDefaults()
        completionActionCombo.currentIndex = CheckCompletionAction.indexOf(
                    typeDefaults.completion_action_default
                )
    }

    function createNode(parentNodeId, title, description) {
        return appWindow.createCheck(
                    parentNodeId,
                    title,
                    description,
                    CheckCompletionAction.valueAt(completionActionCombo.currentIndex)
                )
    }

    function updateNode(nodeId, nodeData, title, description) {
        return appWindow.updateCheck(
                    nodeId,
                    title,
                    description,
                    CheckCompletionAction.valueAt(completionActionCombo.currentIndex)
                )
    }

    ComboBox {
        id: completionActionCombo
        width: parent.width
        label: qsTr("When checked")
        description: qsTr(
                         "Choose what happens when completed. Delete removes this CHECK and its children after the undo period."
                     )
        currentIndex: CheckCompletionAction.indexOf(
                          checkForm.typeDefaults.completion_action_default
                      )

        menu: ContextMenu {
            MenuItem { text: qsTr("Keep in place") }
            MenuItem { text: qsTr("Move to end") }
            MenuItem { text: qsTr("Delete") }
        }
    }
}
