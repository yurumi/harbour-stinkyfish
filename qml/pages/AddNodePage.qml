import QtQuick 2.0
import Sailfish.Silica 1.0

import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

Dialog {
    id: addNodeDialog

    property int parentNodeId: -1
    property string parentNodeTitle: ""
    property int insertAfterNodeId: -1
    property int initialTypeIndex: -1
    property bool showParentContext: false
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
            return null
        }
        var result = nodeFormLoader.item.createNode(
                    parentNodeId,
                    titleField.text,
                    descriptionField.text
                )
        if (!result || result.success !== true) {
            console.log('[Python node create failed]: '
                        + (result && result.error ? result.error : 'Unknown error'))
            return null
        }
        if (result.warning) {
            console.log('[Python node create warning]: ' + result.warning)
        }
        if (insertAfterNodeId >= 0) {
            var reorderResult = appWindow.moveNodeAfter(
                        result.node_id,
                        insertAfterNodeId
                    )
            if (!reorderResult || reorderResult.success !== true) {
                console.log('[Python node reorder failed]: '
                            + (reorderResult && reorderResult.error
                               ? reorderResult.error : 'Unknown error'))
            }
        }
        return result
    }

    function nextNodeTypeIndex() {
        var result = appWindow.getSaveAddNodeType()
        var typeIndex = result && result.success === true
                ? NodeTypeRegistry.indexOfType(result.node_type) : -1
        return typeIndex >= 0 ? typeIndex : typeCombo.currentIndex
    }

    function createSibling() {
        var result = createNode()
        if (!result) {
            return
        }
        pageStack.replace(Qt.resolvedUrl('AddNodePage.qml'), {
            'parentNodeId': parentNodeId,
            'parentNodeTitle': parentNodeTitle,
            'insertAfterNodeId': result.node_id,
            'initialTypeIndex': nextNodeTypeIndex(),
            'showParentContext': showParentContext
        })
    }

    function createChild() {
        var result = createNode()
        if (!result) {
            return
        }
        var childPageProperties = {
            'parentNodeId': result.node_id,
            'parentNodeTitle': titleField.text,
            'initialTypeIndex': nextNodeTypeIndex(),
            'showParentContext': true
        }
        pageStack.replace(Qt.resolvedUrl('NodePage.qml'), {
            'parentNodeId': result.node_id
        }, PageStackAction.Immediate)
        pageStack.push(Qt.resolvedUrl('AddNodePage.qml'), childPageProperties,
                       PageStackAction.Immediate)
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

            Column {
                width: parent.width
                spacing: Theme.paddingSmall

                DialogHeader {
                    width: parent.width
                    acceptText: qsTr('Save')
                    spacing: 0
                }

                Label {
                    x: Theme.horizontalPageMargin
                    width: parent.width - 2 * Theme.horizontalPageMargin
                    text: addNodeDialog.showParentContext
                            ? qsTr('New node (%1)').arg(addNodeDialog.parentNodeTitle)
                            : qsTr('New node')
                    font.family: Theme.fontFamilyHeading
                    font.pixelSize: Theme.fontSizeLarge
                    color: Theme.primaryColor
                    wrapMode: Text.NoWrap
                    elide: Text.ElideRight
                }
            }

            Row {
                width: parent.width
                spacing: Theme.paddingSmall

                Button {
                    width: (parent.width - parent.spacing) / 2
                    text: qsTr('Save + Add Sibling')
                    enabled: addNodeDialog.canAccept
                    onClicked: createSibling()
                }

                Button {
                    width: (parent.width - parent.spacing) / 2
                    text: qsTr('Save + Add Child')
                    enabled: addNodeDialog.canAccept
                    onClicked: createChild()
                }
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
