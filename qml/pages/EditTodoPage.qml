import QtQuick 2.0
import Sailfish.Silica 1.0

Dialog {
    id: editTodoDialog

    property int nodeId: -1
    property var nodeData: null
    readonly property bool hasStatus: nodeData && nodeData.payload
                                      && typeof nodeData.payload.status === 'number'
                                      && isFinite(nodeData.payload.status)
    readonly property bool hasProgressMode: nodeData && nodeData.payload
                                            && (nodeData.payload.progress_mode === 0
                                                || nodeData.payload.progress_mode === 1)

    canAccept: titleField.text.length > 0

    function loadNodeData() {
        if (!nodeData || nodeData.type !== 'TODO') {
            return
        }

        titleField.text = nodeData.title
        descriptionField.text = nodeData.description
        progressSlider.value = hasStatus
                ? nodeData.payload.status
                : 0
        automaticProgressSwitch.checked = hasProgressMode
                && nodeData.payload.progress_mode === 1
    }

    function saveNode() {
        var result = appWindow.updateTodo(
                    nodeId,
                    titleField.text,
                    descriptionField.text,
                    hasStatus ? Math.round(progressSlider.value) : null,
                    hasProgressMode ? (automaticProgressSwitch.checked ? 1 : 0) : null
                )
        if (!result || result.success !== true) {
            console.log('[Python TODO update failed]: '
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
                title: qsTr('Edit TODO')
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
