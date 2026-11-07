import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: todoForm

    readonly property bool isValid: true
    property bool hasValidStatus: false
    property bool hasValidProgressMode: false

    width: parent ? parent.width : 0
    spacing: Theme.paddingLarge

    function loadNodeData(nodeData) {
        if (!nodeData || nodeData.type !== 'TODO') {
            return
        }
        var payload = nodeData.payload ? nodeData.payload : ({})
        hasValidStatus = typeof payload.status === 'number'
                         && isFinite(payload.status)
                         && payload.status >= 0
                         && payload.status <= 100
        hasValidProgressMode = payload.progress_mode === 0
                               || payload.progress_mode === 1

        progressSlider.value = hasValidStatus ? payload.status : 0
        automaticProgressSwitch.checked = hasValidProgressMode
                                          && payload.progress_mode === 1
    }

    function createNode(parentNodeId, title, description) {
        return appWindow.createTodo(
                    parentNodeId,
                    title,
                    description,
                    Math.round(progressSlider.value),
                    automaticProgressSwitch.checked ? 1 : 0
                )
    }

    function updateNode(nodeId, nodeData, title, description) {
        var shouldUpdateStatus = hasValidStatus && !automaticProgressSwitch.checked
        return appWindow.updateTodo(
                    nodeId,
                    title,
                    description,
                    shouldUpdateStatus ? Math.round(progressSlider.value) : null,
                    hasValidProgressMode ? (automaticProgressSwitch.checked ? 1 : 0) : null
                )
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
