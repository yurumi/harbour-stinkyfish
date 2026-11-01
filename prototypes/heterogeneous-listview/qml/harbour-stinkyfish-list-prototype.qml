import QtQuick 2.0
import Sailfish.Silica 1.0

import "prototype"

ApplicationWindow {
    id: appWindow

    initialPage: Component {
        PrototypePage {
            parentNodeId: 0
            nodeSource: appWindow
        }
    }

    allowedOrientations: Orientation.Portrait

    // Deliberately fake, in-memory data. Positions are explicit so the page
    // helper can demonstrate sibling ordering independently of array order.
    property var fakeNodes: [
        { id: 1, parentId: 0, position: 0, type: "NOTE", title: "Welcome note", description: "A short note with one child.", childCount: 1 },
        { id: 2, parentId: 0, position: 1, type: "TODO", title: "Prepare the prototype", description: "Try scrolling through the mixed list, then open a few rows to inspect their children.", priority: "High", state: "In progress", childCount: 2 },
        { id: 3, parentId: 0, position: 2, type: "CALC", title: "Monthly total", description: "A calculation row with its own expression and result summary.", expression: "125 + 80 + 42", result: "247", childCount: 1 },
        { id: 4, parentId: 0, position: 3, type: "FUTURE_KIND", title: "Future node example", description: "This node type is not implemented by the prototype. Its shared title, description, and child count should still remain visible, and the row can still be opened.", childCount: 1 },
        { id: 5, parentId: 0, position: 4, type: "NOTE", title: "A deliberately tall note", description: "This description is intentionally long so that it wraps over several lines on a phone-sized display. It helps exercise content-sized row heights inside the ListView. The full description should remain visible, and the next row should begin only after this entire item has finished rendering.", childCount: 0 },
        { id: 6, parentId: 0, position: 5, type: "TODO", title: "Check row boundaries", description: "Short description.", priority: "Normal", state: "Not started", childCount: 0 },
        { id: 7, parentId: 0, position: 6, type: "CALC", title: "Long calculation context", description: "The explanation for this calculation is longer than its result line, giving the CALC renderer a different overall height from the compact example above.", expression: "(18 × 12) - 17", result: "199", childCount: 0 },
        { id: 8, parentId: 0, position: 7, type: "NOTE", title: "Compact note", description: "One line.", childCount: 0 },
        { id: 9, parentId: 0, position: 8, type: "UNKNOWN_X", title: "Another unknown type", description: "Fallback rows should not vanish even when the type identifier is unfamiliar.", childCount: 0 },
        { id: 10, parentId: 0, position: 9, type: "TODO", title: "Scroll to the bottom", description: "A longer TODO description tests wrapping together with the status and priority fields. Scroll down and back up to check that mixed delegate heights remain stable.", priority: "Low", state: "Not started", childCount: 0 },
        { id: 11, parentId: 0, position: 10, type: "CALC", title: "Small result", description: "Compact calculation.", expression: "6 × 7", result: "42", childCount: 0 },
        { id: 12, parentId: 0, position: 11, type: "NOTE", title: "Last root item", description: "The list has enough items to require scrolling.", childCount: 0 },

        { id: 101, parentId: 1, position: 0, type: "TODO", title: "Child of welcome note", description: "Direct child in the second page.", priority: "Normal", state: "Not started", childCount: 1 },
        { id: 102, parentId: 101, position: 0, type: "NOTE", title: "Grandchild note", description: "Opening a child also demonstrates another level of the same navigation shape.", childCount: 0 },
        { id: 201, parentId: 2, position: 0, type: "NOTE", title: "Review shared shell", description: "Check title, description, child count, and open action.", childCount: 0 },
        { id: 202, parentId: 2, position: 1, type: "CALC", title: "Review loaded height", description: "This child has another renderer and a different component height.", expression: "9 + 4", result: "13", childCount: 0 },
        { id: 301, parentId: 3, position: 0, type: "FUTURE_KIND", title: "Unknown child", description: "Unknown types stay visible on nested pages too.", childCount: 0 },
        { id: 401, parentId: 4, position: 0, type: "NOTE", title: "Child of unknown node", description: "Opening an unknown-type node is still a common navigation action.", childCount: 0 }
    ]

    function childrenOf(parentId) {
        var children = []
        for (var i = 0; i < fakeNodes.length; ++i) {
            if (fakeNodes[i].parentId === parentId) {
                children.push(fakeNodes[i])
            }
        }
        children.sort(function (left, right) {
            return left.position - right.position
        })
        return children
    }

    function titleForNode(nodeId) {
        for (var i = 0; i < fakeNodes.length; ++i) {
            if (fakeNodes[i].id === nodeId) {
                return fakeNodes[i].title
            }
        }
        return "Node"
    }
}
