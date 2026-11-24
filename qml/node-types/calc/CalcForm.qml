import QtQuick 2.0
import Sailfish.Silica 1.0

Column {
    id: calcForm

    readonly property var operators: ['+', '-', '*', '/']
    readonly property bool evaluatesChildren: evaluatesChildrenSwitch.checked
    readonly property bool isValid: evaluatesChildren || valueField.text.trim().length > 0

    width: parent ? parent.width : 0
    spacing: Theme.paddingLarge

    function loadNodeData(nodeData) {
        if (!nodeData || nodeData.type !== 'CALC') {
            return
        }
        evaluatesChildrenSwitch.checked = nodeData.mode === 1
        var operatorIndex = calcForm.operators.indexOf(
                    nodeData.payload ? nodeData.payload.operator : '')
        if (operatorIndex >= 0) {
            operatorCombo.currentIndex = operatorIndex
        }
        valueField.text = nodeData.payload && nodeData.payload.value !== undefined
                ? nodeData.payload.value
                : ''
    }

    function createNode(parentNodeId, title, description) {
        return appWindow.createCalc(
                    parentNodeId,
                    title,
                    description,
                    selectedOperator(),
                    storedValue(),
                    evaluatesChildren ? 1 : 0
                )
    }

    function updateNode(nodeId, nodeData, title, description) {
        return appWindow.updateCalc(
                    nodeId,
                    title,
                    description,
                    selectedOperator(),
                    storedValue(),
                    evaluatesChildren ? 1 : 0
                )
    }

    function selectedOperator() {
        return calcForm.operators[operatorCombo.currentIndex]
    }

    function storedValue() {
        return evaluatesChildren ? '' : valueField.text.trim()
    }

    TextSwitch {
        id: evaluatesChildrenSwitch
        text: qsTr('Evaluates children')
        description: qsTr('Calculate the result from child CALC nodes.')
    }

    ComboBox {
        id: operatorCombo
        width: parent.width
        label: qsTr('CALC operator')

        menu: ContextMenu {
            Repeater {
                model: calcForm.operators
                MenuItem { text: modelData }
            }
        }
    }

    TextField {
        id: valueField
        width: parent.width
        enabled: !evaluatesChildren
        placeholderText: qsTr('Numeric value')
        label: qsTr('Value')
        inputMethodHints: Qt.ImhFormattedNumbersOnly | Qt.ImhPreferNumbers
    }
}
