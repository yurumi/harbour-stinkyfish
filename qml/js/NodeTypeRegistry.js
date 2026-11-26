.pragma library

var nodeTypeDefinitions = [
    {
        "type": "NOTE",
        "label": "NOTE",
        "formComponent": "node-types/note/NoteForm.qml",
        "rowContentComponent": "node-types/note/NoteRowContent.qml"
    },
    {
        "type": "TODO",
        "label": "TODO",
        "formComponent": "node-types/todo/TodoForm.qml",
        "rowContentComponent": "node-types/todo/TodoRowContent.qml"
    },
    {
        "type": "CALC",
        "label": "CALC",
        "formComponent": "node-types/calc/CalcForm.qml",
        "rowContentComponent": "node-types/calc/CalcRowContent.qml"
    },
    {
        "type": "CHECK",
        "label": "CHECK",
        "formComponent": "node-types/check/CheckForm.qml",
        "rowContentComponent": "node-types/check/CheckRowContent.qml",
        "settingsComponent": "node-types/check/CheckSettings.qml"
    }
]

function definitionForType(nodeType) {
    for (var i = 0; i < nodeTypeDefinitions.length; ++i) {
        if (nodeTypeDefinitions[i].type === nodeType) {
            return nodeTypeDefinitions[i]
        }
    }
    return null
}

function indexOfType(nodeType) {
    for (var i = 0; i < nodeTypeDefinitions.length; ++i) {
        if (nodeTypeDefinitions[i].type === nodeType) {
            return i
        }
    }
    return -1
}

function rowContentComponentForType(nodeType) {
    var definition = definitionForType(nodeType)
    return definition && definition.rowContentComponent
            ? definition.rowContentComponent
            : "delegates/row-content/UnknownRowContent.qml"
}

function nodeTypeSettingsDefinitions() {
    var definitions = []
    for (var i = 0; i < nodeTypeDefinitions.length; ++i) {
        if (nodeTypeDefinitions[i].settingsComponent) {
            definitions.push(nodeTypeDefinitions[i])
        }
    }
    return definitions
}
