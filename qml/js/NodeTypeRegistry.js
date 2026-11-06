.pragma library

var nodeTypeDefinitions = [
    {
        "type": "NOTE",
        "label": "NOTE",
        "createPage": "CreateNotePage.qml",
        "editPage": "EditNotePage.qml"
    },
    {
        "type": "TODO",
        "label": "TODO",
        "createPage": "CreateTodoPage.qml",
        "editPage": "EditTodoPage.qml"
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
