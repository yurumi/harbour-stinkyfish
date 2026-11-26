import QtQuick 2.0
import Sailfish.Silica 1.0

import "CheckCompletionAction.js" as CheckCompletionAction

Column {
    id: checkSettings

    property bool loadingSettings: false
    property bool settingsLoaded: false
    property var lastSavedSettings: ({})

    width: parent ? parent.width : 0

    function loadSettings() {
        var result = appWindow.readNodeTypeSettings("CHECK")
        if (!result || result.success !== true) {
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not load CHECK settings"))
            lastSavedSettings = { "completion_action_default": selectedAction() }
            settingsLoaded = true
            return
        }

        loadingSettings = true
        completionActionCombo.currentIndex = CheckCompletionAction.indexOf(
                    result.settings.completion_action_default
                )
        lastSavedSettings = { "completion_action_default": selectedAction() }
        loadingSettings = false
        settingsLoaded = true

        if (result.warning) {
            Notices.show(result.warning)
        }
    }

    function saveSettings() {
        if (loadingSettings || !settingsLoaded) {
            return
        }

        var updatedSettings = { "completion_action_default": selectedAction() }
        var result = appWindow.writeNodeTypeSettings("CHECK", updatedSettings)
        if (!result || result.success !== true) {
            loadingSettings = true
            completionActionCombo.currentIndex = CheckCompletionAction.indexOf(
                        lastSavedSettings.completion_action_default
                    )
            loadingSettings = false
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not save CHECK settings"))
            return
        }
        lastSavedSettings = updatedSettings
    }

    function selectedAction() {
        return CheckCompletionAction.valueAt(completionActionCombo.currentIndex)
    }

    Component.onCompleted: loadSettings()

    SectionHeader {
        text: qsTr("CHECK")
    }

    ComboBox {
        id: completionActionCombo
        width: parent.width
        label: qsTr("Default for new CHECKs")
        description: qsTr("Changes apply only to newly created CHECKs.")
        currentIndex: CheckCompletionAction.indexOf(CheckCompletionAction.DELETE)
        onCurrentIndexChanged: checkSettings.saveSettings()

        menu: ContextMenu {
            MenuItem { text: qsTr("Keep in place") }
            MenuItem { text: qsTr("Move to end") }
            MenuItem { text: qsTr("Delete") }
        }
    }
}
