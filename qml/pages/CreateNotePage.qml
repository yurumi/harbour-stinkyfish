import QtQuick 2.0
import Sailfish.Silica 1.0

Dialog {
    id: createNoteDialog

    property int parentNodeId: -1

    canAccept: titleField.text.length > 0

    function createNode() {
        var result = appWindow.createNote(
                    parentNodeId,
                    titleField.text,
                    descriptionField.text,
                    priorityCombo.currentIndex
                )
        if (!result || result.success !== true) {
            console.log('[Python NOTE create failed]: '
                        + (result && result.error ? result.error : 'Unknown error'))
            return false
        }
        return true
    }

    function createSibling() {
        if (!createNode()) {
            return
        }
        pageStack.replace(Qt.resolvedUrl('CreateNotePage.qml'), {
            'parentNodeId': parentNodeId
        })
    }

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
                title: qsTr('New NOTE')
            }

            Button {
                text: qsTr('Save + Add Sibling')
                enabled: createNoteDialog.canAccept
                onClicked: createSibling()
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

            ComboBox {
                id: priorityCombo
                width: parent.width
                label: qsTr('Priority')
                currentIndex: 0

                menu: ContextMenu {
                    MenuItem { text: qsTr('NO') }
                    MenuItem { text: qsTr('LOW') }
                    MenuItem { text: qsTr('MEDIUM') }
                    MenuItem { text: qsTr('HIGH') }
                }
            }
        }
    }
}
