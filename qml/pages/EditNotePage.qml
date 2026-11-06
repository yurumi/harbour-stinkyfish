import QtQuick 2.0
import Sailfish.Silica 1.0

Dialog {
    id: editNoteDialog

    property int nodeId: -1
    property var nodeData: null

    canAccept: titleField.text.length > 0

    function loadNodeData() {
        if (!nodeData || nodeData.type !== 'NOTE') {
            return
        }

        titleField.text = nodeData.title
        descriptionField.text = nodeData.description
        priorityCombo.currentIndex = nodeData.priority
    }

    function saveNode() {
        var result = appWindow.updateNote(
                    nodeId,
                    titleField.text,
                    descriptionField.text,
                    priorityCombo.currentIndex
                )
        if (!result || result.success !== true) {
            console.log('[Python NOTE update failed]: '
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
        contentHeight: editComponentsColumn.height

        Column {
            id: editComponentsColumn
            width: parent.width
            spacing: Theme.paddingLarge

            DialogHeader {
                acceptText: 'Save'
                title: 'Edit note'
            }

            TextField {
                id: titleField
                width: parent.width
                placeholderText: 'Node title'
                label: 'Title'
                focus: true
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
                id: priorityCombo
                width: parent.width
                label: 'Priority'
                currentIndex: 0

                menu: ContextMenu {
                    MenuItem { text: 'NO' }
                    MenuItem { text: 'LOW' }
                    MenuItem { text: 'MEDIUM' }
                    MenuItem { text: 'HIGH' }
                }
            }
        }
    }
}
