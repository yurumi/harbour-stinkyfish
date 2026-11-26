import QtQuick 2.0
import Sailfish.Silica 1.0

import "SearchScope.js" as SearchScope

Column {
    id: applicationSettings

    property bool loadingSettings: false
    property bool settingsLoaded: false

    width: parent ? parent.width : 0

    function loadSettings() {
        var result = appWindow.readApplicationSettings()
        loadingSettings = true
        if (!result || result.success !== true) {
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not load application settings"))
            scopeCombo.currentIndex = SearchScope.indexOf(SearchScope.ALL_NODES)
        } else {
            var scopeIndex = SearchScope.indexOf(
                        result.settings.default_search_scope
                    )
            scopeCombo.currentIndex = scopeIndex >= 0
                    ? scopeIndex : SearchScope.indexOf(SearchScope.ALL_NODES)
            if (result.warning) {
                Notices.show(result.warning)
            }
        }
        settingsLoaded = true
        loadingSettings = false
    }

    function saveSettings() {
        if (loadingSettings || !settingsLoaded) {
            return
        }

        var updatedSettings = { "default_search_scope": selectedScope() }
        var result = appWindow.writeApplicationSettings(updatedSettings)
        if (!result || result.success !== true) {
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not save application settings"))
        }
    }

    function selectedScope() {
        return SearchScope.values[scopeCombo.currentIndex]
    }

    Component.onCompleted: loadSettings()

    SectionHeader {
        text: qsTr("Application")
    }

    ComboBox {
        id: scopeCombo
        width: parent.width
        label: qsTr("Default search scope")
        currentIndex: SearchScope.indexOf(SearchScope.ALL_NODES)

        menu: ContextMenu {
            MenuItem { text: qsTr("All nodes") }
            MenuItem { text: qsTr("Current subtree") }
            MenuItem { text: qsTr("Current level") }
        }

        onCurrentIndexChanged: applicationSettings.saveSettings()
    }
}
