import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

Dialog {
    id: editNodeDialog

    property int nodeId: -1
    property var nodeData: null
    readonly property var typeDefinition: NodeTypeRegistry.definitionForType(
                                              nodeData ? nodeData.type : '')

    canAccept: titleField.text.length > 0
               && nodeFormLoader.item !== null
               && nodeFormLoader.item.isValid

    function loadNodeData() {
        if (!nodeData) {
            return
        }
        titleField.text = nodeData.title ? nodeData.title : ''
        descriptionField.text = nodeData.description ? nodeData.description : ''
        if (nodeFormLoader.item) {
            nodeFormLoader.item.loadNodeData(nodeData)
        }
    }

    function saveNode() {
        if (!nodeFormLoader.item) {
            return false
        }
        var result = nodeFormLoader.item.updateNode(
                    nodeId,
                    nodeData,
                    titleField.text,
                    descriptionField.text
                )
        if (!result || result.success !== true) {
            console.log('[Python node update failed]: '
                        + (result && result.error ? result.error : 'Unknown error'))
            return false
        }
        return true
    }

    Component.onCompleted: loadNodeData()
    onAccepted: saveNode()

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
                title: editNodeDialog.typeDefinition
                       ? qsTr('Edit %1').arg(editNodeDialog.typeDefinition.label)
                       : qsTr('Edit node')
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
                source: editNodeDialog.typeDefinition
                        ? Qt.resolvedUrl('../delegates/node-forms/'
                                         + editNodeDialog.typeDefinition.formComponent)
                        : ''
                height: item ? item.implicitHeight : 0
                onLoaded: {
                    if (item && editNodeDialog.nodeData) {
                        item.loadNodeData(editNodeDialog.nodeData)
                    }
                }
            }
        }

        VerticalScrollDecorator { }
    }
}
