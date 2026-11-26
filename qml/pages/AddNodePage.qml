import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

Dialog {
    id: addNodeDialog

    property int parentNodeId: -1
    property int initialTypeIndex: -1
    property var availableNodeTypes: NodeTypeRegistry.nodeTypeDefinitions
    readonly property var selectedTypeDefinition: (
        typeCombo.currentIndex >= 0
        && typeCombo.currentIndex < availableNodeTypes.length
    ) ? availableNodeTypes[typeCombo.currentIndex] : null

    canAccept: titleField.text.length > 0
               && nodeFormLoader.item !== null
               && nodeFormLoader.item.isValid

    function createNode() {
        if (!nodeFormLoader.item) {
            return false
        }
        var result = nodeFormLoader.item.createNode(
                    parentNodeId,
                    titleField.text,
                    descriptionField.text
                )
        if (!result || result.success !== true) {
            console.log('[Python node create failed]: '
                        + (result && result.error ? result.error : 'Unknown error'))
            return false
        }
        if (result.warning) {
            console.log('[Python node create warning]: ' + result.warning)
        }
        return true
    }

    function createSibling() {
        if (!createNode()) {
            return
        }
        pageStack.replace(Qt.resolvedUrl('AddNodePage.qml'), {
            'parentNodeId': parentNodeId,
            'initialTypeIndex': typeCombo.currentIndex
        })
    }

    function loadInitialType() {
        if (initialTypeIndex >= 0) {
            typeCombo.currentIndex = initialTypeIndex < availableNodeTypes.length
                    ? initialTypeIndex : 0
            return
        }

        var result = appWindow.getDefaultNodeType()
        var typeIndex = result && result.success === true
                ? NodeTypeRegistry.indexOfType(result.node_type) : 0
        typeCombo.currentIndex = typeIndex >= 0 ? typeIndex : 0
    }

    Component.onCompleted: loadInitialType()

    onAccepted: createNode()

    SilicaFlickable {
        anchors.fill: parent
        contentWidth: parent.width
        contentHeight: componentsColumn.height

        Column {
            id: componentsColumn
            width: parent.width
            spacing: Theme.paddingLarge

            DialogHeader {
                acceptText: qsTr('Save')
                title: qsTr('New node')
            }

            Button {
                text: qsTr('Save + Add Sibling')
                enabled: addNodeDialog.canAccept
                onClicked: createSibling()
            }

            ComboBox {
                id: typeCombo
                width: parent.width
                label: qsTr('Node type')
                currentIndex: addNodeDialog.initialTypeIndex

                menu: ContextMenu {
                    Repeater {
                        model: addNodeDialog.availableNodeTypes
                        MenuItem { text: modelData.label }
                    }
                }
            }

            TextField {
                id: titleField
                width: parent.width
                placeholderText: qsTr('Node title')
                label: qsTr('Title')
                focus: true
                EnterKey.enabled: text.length > 0
                EnterKey.iconSource: 'image://theme/icon-m-enter-next'
                EnterKey.onClicked: descriptionField.focus = true
            }

            TextField {
                id: descriptionField
                width: parent.width
                placeholderText: qsTr('Node description')
                label: qsTr('Description')
            }

            Loader {
                id: nodeFormLoader
                width: parent.width
                source: addNodeDialog.selectedTypeDefinition
                        && addNodeDialog.selectedTypeDefinition.formComponent.length > 0
                        ? Qt.resolvedUrl('../'
                                         + addNodeDialog.selectedTypeDefinition.formComponent)
                        : ''
                height: item ? item.implicitHeight : 0
            }
        }

        VerticalScrollDecorator { }
    }
}
