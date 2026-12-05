import QtQuick 2.0
import Sailfish.Silica 1.0
import io.thp.pyotherside 1.4

import 'pages'
import 'delegates'
import 'js/Database.js' as Database

ApplicationWindow
{
    id: appWindow
    initialPage: Component { NodePage { id: nodePage; parentNodeId: 0 } }
    state: 'VIEW'

    cover: Qt.resolvedUrl('cover/CoverPage.qml')
    allowedOrientations: Orientation.Portrait
    _defaultPageOrientations: Orientation.Portrait

    property var pendingActionNodeIds: []
    property int pendingActionSourceParentId: -1
    property bool pythonBackendReady: false
    property var pendingPythonCalls: []

    function beginPendingActions(nodeIds, sourceParentId) {
        if (!nodeIds || nodeIds.length === 0) {
            return false
        }

        pendingActionNodeIds = nodeIds.slice()
        pendingActionSourceParentId = sourceParentId
        state = 'ACTION_PENDING'
        return true
    }

    function clearPendingActions() {
        pendingActionNodeIds = []
        pendingActionSourceParentId = -1
        state = 'VIEW'
    }

    function _callPython(methodName, args, callback) {
        var call = {
            'methodName': methodName,
            'args': args,
            'callback': callback
        }

        if (pythonBackendReady) {
            _dispatchPythonCall(call)
        } else {
            pendingPythonCalls.push(call)
        }
    }

    function _dispatchPythonCall(call) {
        pythonBridge.call(
            'harbour_stinkyfish.entry_point.' + call.methodName,
            call.args,
            call.callback
        )
    }

    function _flushPendingPythonCalls() {
        while (pendingPythonCalls.length > 0) {
            _dispatchPythonCall(pendingPythonCalls.shift())
        }
    }

    function childrenOf(parentId, callback) {
        _callPython('children_of', [parentId], callback)
    }

    function nodeById(nodeId, callback) {
        _callPython('node_by_id', [nodeId], callback)
    }

    function searchNodes(criteria, callback) {
        _callPython('search_nodes', [criteria], callback)
    }

    function createNote(parentId, title, description, priority) {
        return _callPythonSync('create_note', [parentId, title, description, priority])
    }

    function createTodo(parentId, title, description, status, mode) {
        return _callPythonSync('create_todo', [parentId, title, description, status, mode])
    }

    function createCalc(parentId, title, description, operator, value, mode) {
        return _callPythonSync('create_calc', [parentId, title, description, operator, value, mode])
    }

    function createCheck(parentId, title, description, completionAction) {
        return _callPythonSync(
            'create_check',
            [parentId, title, description, completionAction]
        )
    }

    function updateNote(nodeId, title, description, priority) {
        return _callPythonSync('update_note', [nodeId, title, description, priority])
    }

    function updateTodo(nodeId, title, description, status, mode) {
        return _callPythonSync('update_todo', [nodeId, title, description, status, mode])
    }

    function updateCalc(nodeId, title, description, operator, value, mode) {
        return _callPythonSync('update_calc', [nodeId, title, description, operator, value, mode])
    }

    function updateCheck(nodeId, title, description, completionAction) {
        return _callPythonSync(
            'update_check',
            [nodeId, title, description, completionAction]
        )
    }

    function setCheckState(nodeId, isChecked) {
        return _callPythonSync('set_check_state', [nodeId, isChecked])
    }

    function readNodeTypeSettings(nodeType) {
        return _callPythonSync('read_node_type_settings', [nodeType])
    }

    function writeNodeTypeSettings(nodeType, values) {
        return _callPythonSync('write_node_type_settings', [nodeType, values])
    }

    function readApplicationSettings() {
        return _callPythonSync('read_application_settings', [])
    }

    function writeApplicationSettings(values) {
        return _callPythonSync('write_application_settings', [values])
    }

    function getDefaultNodeType() {
        return _callPythonSync('get_default_node_type', [])
    }

    function getSaveAddNodeType() {
        return _callPythonSync('get_save_add_node_type', [])
    }

    function deleteNodes(nodeIds) {
        return _callPythonSync('delete_nodes', [nodeIds])
    }

    function moveNodesInDirection(nodeIds, direction) {
        return _callPythonSync('move_nodes_in_direction', [nodeIds, direction])
    }

    function moveNodeAfter(nodeId, siblingId) {
        return _callPythonSync('move_node_after', [nodeId, siblingId])
    }

    function transferNodesToParent(nodeIds, destinationParentId) {
        return _callPythonSync(
            'transfer_nodes_to_parent',
            [nodeIds, destinationParentId]
        )
    }

    function cloneNodesToParent(nodeIds, destinationParentId) {
        return _callPythonSync(
            'clone_nodes_to_parent',
            [nodeIds, destinationParentId]
        )
    }

    function _callPythonSync(methodName, args) {
        if (!pythonBackendReady) {
            return {'success': false, 'error': 'Python backend is not ready'}
        }

        return pythonBridge.call_sync(
            'harbour_stinkyfish.entry_point.' + methodName,
            args
        )
    }

    states: [
        State {
            name: 'VIEW'
        },
        State {
            name: 'SELECT'
        },
        State {
            name: 'ACTION_PENDING'
        }
    ]

    Item {
        id: initDataItem

        Component.onCompleted: {
            Database.checkDbVersion()
            /* Database.clear() */
            /* Database.createNodeTodo({'parentId': 0, 'position': 0, 'type': Database.nodeTypeTODO, 'title': 'todo 0.0', 'description': 'uvleg uvle gvl e', 'priority': 0, 'due_date': ''}) */
            /* Database.createNodeTodo({'parentId': 0, 'position': 1, 'type': Database.nodeTypeTODO, 'title': 'todo 0.1', 'description': '', 'priority': 1, 'due_date': ''}) */
            /* Database.createNodeTodo({'parentId': 1, 'position': 0, 'type': Database.nodeTypeTODO, 'title': 'todo 1.0', 'description': 'vflg', 'priority': 2, 'due_date': ''}) */

            Database.printTables()
        }
    }

    Python {
        id: pythonBridge

        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl('../python'));
            importModule('harbour_stinkyfish.entry_point', function () {
                appWindow.pythonBackendReady = true;
                appWindow._flushPendingPythonCalls();
                appWindow.childrenOf(0, function (result) {
                    console.log('[Python children]: ' + JSON.stringify(result));
                });
            });
        }

        onError: {
            console.log('[Python bridge error]: ' + traceback);
        }
    }

    Component.onDestruction: {
        /* console.log('Destroy Database') */
        /* Database.clear() */
    }

}
