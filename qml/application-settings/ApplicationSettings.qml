import QtQuick 2.0
import Sailfish.Silica 1.0

import "SearchScope.js" as SearchScope
import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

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
            defaultNodeTypeCombo.currentIndex = 0
            saveAddNodeTypeCombo.currentIndex = 0
        } else {
            var scopeIndex = SearchScope.indexOf(
                        result.settings.default_search_scope
                    )
            scopeCombo.currentIndex = scopeIndex >= 0
                    ? scopeIndex : SearchScope.indexOf(SearchScope.ALL_NODES)
            var nodeTypeIndex = defaultNodeTypeIndex(
                        result.settings.default_node_type
                    )
            defaultNodeTypeCombo.currentIndex = nodeTypeIndex >= 0
                    ? nodeTypeIndex : 0
            saveAddNodeTypeCombo.currentIndex = saveAddNodeTypeIndex(
                        result.settings.save_add_node_type
                    )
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

    function defaultNodeTypeIndex(nodeType) {
        if (nodeType === "last_created") {
            return 0
        }
        var typeIndex = NodeTypeRegistry.indexOfType(nodeType)
        return typeIndex >= 0 ? typeIndex + 1 : -1
    }

    function selectedDefaultNodeType() {
        if (defaultNodeTypeCombo.currentIndex === 0) {
            return "last_created"
        }
        return NodeTypeRegistry.nodeTypeDefinitions[
                    defaultNodeTypeCombo.currentIndex - 1
                ].type
    }

    function saveDefaultNodeType() {
        if (loadingSettings || !settingsLoaded) {
            return
        }

        var updatedSettings = { "default_node_type": selectedDefaultNodeType() }
        var result = appWindow.writeApplicationSettings(updatedSettings)
        if (!result || result.success !== true) {
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not save application settings"))
        }
    }

    function saveAddNodeTypeIndex(nodeTypeMode) {
        return nodeTypeMode === "general_default" ? 1 : 0
    }

    function selectedSaveAddNodeType() {
        return saveAddNodeTypeCombo.currentIndex === 1
                ? "general_default" : "last_created"
    }

    function saveSaveAddNodeType() {
        if (loadingSettings || !settingsLoaded) {
            return
        }

        var updatedSettings = {
            "save_add_node_type": selectedSaveAddNodeType()
        }
        var result = appWindow.writeApplicationSettings(updatedSettings)
        if (!result || result.success !== true) {
            Notices.show(result && result.error
                         ? result.error : qsTr("Could not save application settings"))
        }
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

    ComboBox {
        id: defaultNodeTypeCombo
        width: parent.width
        label: qsTr("Default node type")
        currentIndex: 0

        menu: ContextMenu {
            MenuItem { text: qsTr("Last created") }
            Repeater {
                model: NodeTypeRegistry.nodeTypeDefinitions
                MenuItem { text: modelData.label }
            }
        }

        onCurrentIndexChanged: applicationSettings.saveDefaultNodeType()
    }

    ComboBox {
        id: saveAddNodeTypeCombo
        width: parent.width
        label: qsTr("Save + Add node type")
        currentIndex: 0

        menu: ContextMenu {
            MenuItem { text: qsTr("Last created") }
            MenuItem { text: qsTr("Use general default") }
        }

        onCurrentIndexChanged: applicationSettings.saveSaveAddNodeType()
    }
}
