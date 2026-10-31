import QtQuick 2.0
import Sailfish.Silica 1.0

Dialog {
    id: addDialog
    state: 'CREATE'

    property var parentPage: null
    property var nodeData: null
    property int nodeId: -1
    property int parentNodeId: -1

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
        } else {
            result = appWindow.createNote(
                parentNodeId,
                titleField.text,
                descriptionField.text,
                priorityCombo.currentIndex
            )
        }

        if (!result || result.success !== true) {
            console.log('[Python note save failed]: ' + (result && result.error ? result.error : 'Unknown error'))
            return false
        }

        if (state === 'CREATE') {
            nodeId = result.node_id
        }

        return true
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
                title: state === 'EDIT' ? 'Edit note' : 'New note'
            }

            Row {
                width: parent.width
                ComboBox {
                    id: priorityCombo
                    width: parent.width / 2
                    label: 'Priority'
                    currentIndex: 0

                    menu: ContextMenu {
                        MenuItem { text: 'NO' }
                        MenuItem { text: 'LOW' }
                        MenuItem { text: 'MEDIUM' }
                        MenuItem { text: 'HIGH' }
                    }
                }

                Button {
                    text: 'Save + Add Sibling'
                    enabled: canAccept
                    onClicked: {
                        if (acceptNode()) {
                            pageStack.replace(Qt.resolvedUrl('AddItemPage.qml'), {
                                'parentNodeId': parentNodeId,
                                'parentPage': parentPage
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

        }// Column
    }// Flickable
}// Page
