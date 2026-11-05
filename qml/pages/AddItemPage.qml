import QtQuick 2.0
import Sailfish.Silica 1.0

Dialog {
    id: addDialog
    state: 'CREATE'

    property var parentPage: null
    property var nodeData: null
    property int nodeId: -1
    property int parentNodeId: -1
    property string initialNodeType: 'NOTE'
    readonly property string selectedNodeType: nodeTypeCombo.currentIndex === 1 ? 'TODO' : 'NOTE'

    canAccept: titleField.text.length > 0

    states: [
        State {
            name: 'CREATE'
        },
        State {
            name: 'EDIT'
        }
    ]

    function _loadNodeData() {
        if (!nodeData || nodeData.type !== 'NOTE') {
            return
        }

        state = 'EDIT'
        nodeId = nodeData.id
        parentNodeId = nodeData.parent_id
        titleField.text = nodeData.title
        descriptionField.text = nodeData.description
        priorityCombo.currentIndex = nodeData.priority
    }

    onNodeIdChanged: _loadNodeData()
    onNodeDataChanged: _loadNodeData()

    function acceptNode() {
        var result
        if (state === 'EDIT') {
            result = appWindow.updateNote(
                nodeId,
                titleField.text,
                descriptionField.text,
                priorityCombo.currentIndex
            )
        } else if (selectedNodeType === 'TODO') {
            result = appWindow.createTodo(
                parentNodeId,
                titleField.text,
                descriptionField.text,
                Math.round(todoStatusSlider.value),
                todoAutomaticSwitch.checked ? 1 : 0
            )
        } else {
            result = appWindow.createNote(
                parentNodeId,
                titleField.text,
                descriptionField.text,
                priorityCombo.currentIndex
            )
        }

        if (!result || result.success !== true) {
            console.log('[Python node save failed]: ' + (result && result.error ? result.error : 'Unknown error'))
            return false
        }

        if (state === 'CREATE') {
            nodeId = result.node_id
        }

        return true
    }

    Component.onCompleted: {
        if (initialNodeType === 'TODO') {
            nodeTypeCombo.currentIndex = 1
        }
    }

    onAccepted: acceptNode()

    SilicaFlickable {
        anchors.fill: parent
        contentWidth: parent.width
        contentHeight: addComponentsColumn.height

        Column {
            id: addComponentsColumn
            width: parent.width
            spacing: Theme.paddingLarge

            DialogHeader {
                acceptText: 'Save'
                title: state === 'EDIT'
                       ? 'Edit note'
                       : 'New ' + addDialog.selectedNodeType
            }

            Row {
                width: parent.width
                Button {
                    text: 'Save + Add Sibling'
                    enabled: canAccept
                    onClicked: {
                        if (acceptNode()) {
                            pageStack.replace(Qt.resolvedUrl('AddItemPage.qml'), {
                                'parentNodeId': parentNodeId,
                                'parentPage': parentPage,
                                'initialNodeType': addDialog.selectedNodeType
                            })
                        }
                    }
                }
            }

            TextField {
                id: titleField
                width: parent.width
                placeholderText: 'Node title'
                label: 'Title'
                focus: addDialog.state === 'CREATE'
                EnterKey.enabled: text.length > 0
                EnterKey.iconSource: 'image://theme/icon-m-enter-next'
                EnterKey.onClicked: descriptionField.focus = true
            }
            TextField {
                id: descriptionField
                width: parent.width
                placeholderText: 'Node description'
                label: 'Description'
            }

            ComboBox {
                id: nodeTypeCombo
                width: parent.width
                label: 'Node type'
                visible: addDialog.state === 'CREATE'

                menu: ContextMenu {
                    MenuItem { text: 'NOTE' }
                    MenuItem { text: 'TODO' }
                }
            }

            Slider {
                id: todoStatusSlider
                width: parent.width
                visible: addDialog.state === 'CREATE' && addDialog.selectedNodeType === 'TODO'
                enabled: !todoAutomaticSwitch.checked
                label: 'TODO progress'
                minimumValue: 0
                maximumValue: 100
                stepSize: 1
                value: 0
                valueText: Math.round(value) + ' %'
            }

            TextSwitch {
                id: todoAutomaticSwitch
                visible: addDialog.state === 'CREATE' && addDialog.selectedNodeType === 'TODO'
                text: 'Automatic progress'
                description: 'Derive progress from child TODO nodes.'
            }

            ComboBox {
                id: priorityCombo
                width: parent.width
                label: 'Priority'
                visible: addDialog.state === 'EDIT' || addDialog.selectedNodeType === 'NOTE'
                currentIndex: 0

                menu: ContextMenu {
                    MenuItem { text: 'NO' }
                    MenuItem { text: 'LOW' }
                    MenuItem { text: 'MEDIUM' }
                    MenuItem { text: 'HIGH' }
                }
            }

        }// Column
    }// Flickable
}// Page
