import QtQuick 2.0
import Sailfish.Silica 1.0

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
            lastSavedSettings = {
                "auto_delete_default": autoDeleteSwitch.checked,
                "move_to_end_default": moveToEndSwitch.checked
            }
            settingsLoaded = true
            return
        }

        loadingSettings = true
        autoDeleteSwitch.checked = result.settings.auto_delete_default
        moveToEndSwitch.checked = result.settings.move_to_end_default
        lastSavedSettings = {
            "auto_delete_default": autoDeleteSwitch.checked,
            "move_to_end_default": moveToEndSwitch.checked
        }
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

        var updatedSettings = {
            "auto_delete_default": autoDeleteSwitch.checked,
            "move_to_end_default": moveToEndSwitch.checked
        }
        var result = appWindow.writeNodeTypeSettings("CHECK", updatedSettings)
        if (!result || result.success !== true) {
            loadingSettings = true
            autoDeleteSwitch.checked = lastSavedSettings.auto_delete_default
            moveToEndSwitch.checked = lastSavedSettings.move_to_end_default
            loadingSettings = false
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not save CHECK settings"))
            return
        }
        lastSavedSettings = updatedSettings
    }

    Component.onCompleted: loadSettings()

    SectionHeader {
        text: qsTr("CHECK")
    }

    TextSwitch {
        id: autoDeleteSwitch
        text: qsTr("Delete CHECKs when checked by default")
        description: qsTr("New CHECKs use this default; existing CHECKs keep their own setting.")
        checked: true
        onCheckedChanged: checkSettings.saveSettings()
    }

    TextSwitch {
        id: moveToEndSwitch
        text: qsTr("Move completed CHECKs to the end by default")
        description: qsTr("New CHECKs use this default; existing CHECKs keep their own setting.")
        checked: true
        onCheckedChanged: checkSettings.saveSettings()
    }
}
