import QtQuick 2.0
import Sailfish.Silica 1.0

Dialog {
    id: createTodoDialog

    property int parentNodeId: -1

    canAccept: titleField.text.length > 0

    function createNode() {
        var result = appWindow.createTodo(
                    parentNodeId,
                    titleField.text,
                    descriptionField.text,
                    Math.round(progressSlider.value),
                    automaticProgressSwitch.checked ? 1 : 0
                )
        if (!result || result.success !== true) {
            console.log('[Python TODO create failed]: '
                        + (result && result.error ? result.error : 'Unknown error'))
            return false
        }
        return true
    }

    function createSibling() {
        if (!createNode()) {
            return
        }
        pageStack.replace(Qt.resolvedUrl('CreateTodoPage.qml'), {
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
                title: qsTr('New TODO')
            }

            Button {
                text: qsTr('Save + Add Sibling')
                enabled: createTodoDialog.canAccept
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

            Slider {
                id: progressSlider
                width: parent.width
                enabled: !automaticProgressSwitch.checked
                label: qsTr('TODO progress')
                minimumValue: 0
                maximumValue: 100
                stepSize: 1
                value: 0
                valueText: Math.round(value) + ' %'
            }

            TextSwitch {
                id: automaticProgressSwitch
                text: qsTr('Automatic progress')
                description: qsTr('Derive progress from child TODO nodes.')
            }
        }
    }
}
