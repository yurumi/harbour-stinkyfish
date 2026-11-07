.pragma library

var nodeTypeDefinitions = [
    {
        "type": "NOTE",
        "label": "NOTE",
        "formComponent": "NoteForm.qml",
        "rowContentComponent": "NoteRowContent.qml"
    },
    {
        "type": "TODO",
        "label": "TODO",
        "formComponent": "TodoForm.qml",
        "rowContentComponent": "TodoRowContent.qml"
    },
    {
        "type": "CALC",
        "label": "CALC",
        "formComponent": "CalcForm.qml",
        "rowContentComponent": "CalcRowContent.qml"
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

function rowContentComponentForType(nodeType) {
    var definition = definitionForType(nodeType)
    return definition && definition.rowContentComponent
            ? definition.rowContentComponent
            : "UnknownRowContent.qml"
}
