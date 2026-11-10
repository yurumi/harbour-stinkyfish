import QtQuick 2.0
import Sailfish.Silica 1.0

Page {
    id: page

    // Three layouts for the existing selection controls, switchable with the
    // prototype bar. Rows and actions are deliberately fake and in-memory.
    property int variant: 0
    property bool selectionMode: false
    property bool cutPending: false
    property int pendingCutCount: 0
    property var selectedIds: []
    property var nodes: [
        { id: 1, title: "Welcome note", description: "A short note with one child.", type: "NOTE", children: 1 },
        { id: 2, title: "Prepare the prototype", description: "Review the current list and try the selection controls.", type: "TODO", children: 2 },
        { id: 3, title: "Monthly total", description: "125 + 80 + 42 = 247", type: "CALC", children: 1 },
        { id: 4, title: "Future node example", description: "A longer description to keep the familiar, content-sized row feel.", type: "NOTE", children: 0 },
        { id: 5, title: "Check row boundaries", description: "Short description.", type: "TODO", children: 0 },
        { id: 6, title: "Small result", description: "6 × 7 = 42", type: "CALC", children: 0 },
        { id: 7, title: "Compact note", description: "One line.", type: "NOTE", children: 0 },
        { id: 8, title: "Scroll to the bottom", description: "A few more rows make the list scroll while the controls are open.", type: "TODO", children: 0 },
        { id: 9, title: "Last root item", description: "Dummy content only.", type: "NOTE", children: 0 }
    ]

    readonly property int controlHeight: Theme.itemSizeLarge
    readonly property int variantBarHeight: Theme.itemSizeSmall + Theme.paddingSmall
    readonly property int topPanelHeight: variant === 0 && (selectionMode || cutPending)
                                          ? controlHeight : 0
    readonly property int bottomPanelHeight: selectionMode
                                             ? (variant === 0 ? controlHeight : (variant === 1 ? controlHeight * 2 : 0))
                                             : (cutPending && variant === 1 ? controlHeight : 0)

    function toggleSelection(nodeId) {
        var updatedIds = selectedIds.slice()
        var selectedIndex = updatedIds.indexOf(nodeId)
        if (selectedIndex === -1) {
            updatedIds.push(nodeId)
        } else {
            updatedIds.splice(selectedIndex, 1)
        }
        selectedIds = updatedIds
    }

    function enterSelectionMode(nodeId) {
        cutPending = false
        pendingCutCount = 0
        selectedIds = nodeId === undefined ? [] : [nodeId]
        selectionMode = true
    }

    function leaveSelectionMode() {
        selectionMode = false
        selectedIds = []
    }

    function canMove(direction) {
        if (selectedIds.length === 0) {
            return false
        }
        var first = -1
        var last = -1
        for (var i = 0; i < nodes.length; ++i) {
            if (selectedIds.indexOf(nodes[i].id) !== -1) {
                if (first === -1) {
                    first = i
                }
                last = i
            }
        }
        return direction === "up" || direction === "top" ? first > 0 : last < nodes.length - 1
    }

    function moveSelection(direction) {
        if (!canMove(direction)) {
            return
        }
        var updatedNodes = nodes.slice()
        if (direction === "top") {
            var selected = []
            var unselected = []
            for (var i = 0; i < updatedNodes.length; ++i) {
                (selectedIds.indexOf(updatedNodes[i].id) !== -1 ? selected : unselected).push(updatedNodes[i])
            }
            updatedNodes = selected.concat(unselected)
        } else if (direction === "bottom") {
            var remaining = []
            var moved = []
            for (var j = 0; j < updatedNodes.length; ++j) {
                (selectedIds.indexOf(updatedNodes[j].id) !== -1 ? moved : remaining).push(updatedNodes[j])
            }
            updatedNodes = remaining.concat(moved)
        } else if (direction === "up") {
            for (var upIndex = 1; upIndex < updatedNodes.length; ++upIndex) {
                if (selectedIds.indexOf(updatedNodes[upIndex].id) !== -1
                        && selectedIds.indexOf(updatedNodes[upIndex - 1].id) === -1) {
                    var above = updatedNodes[upIndex - 1]
                    updatedNodes[upIndex - 1] = updatedNodes[upIndex]
                    updatedNodes[upIndex] = above
                }
            }
        } else {
            for (var downIndex = updatedNodes.length - 2; downIndex >= 0; --downIndex) {
                if (selectedIds.indexOf(updatedNodes[downIndex].id) !== -1
                        && selectedIds.indexOf(updatedNodes[downIndex + 1].id) === -1) {
                    var below = updatedNodes[downIndex + 1]
                    updatedNodes[downIndex + 1] = updatedNodes[downIndex]
                    updatedNodes[downIndex] = below
                }
            }
        }
        nodes = updatedNodes
    }

    function stageCut() {
        if (selectedIds.length === 0) {
            return
        }
        pendingCutCount = selectedIds.length
        cutPending = true
        leaveSelectionMode()
    }

    function cancelCut() {
        cutPending = false
        pendingCutCount = 0
    }

    function finishPastePreview() {
        // No transfer occurs: this only dismisses the illustrative pending bar.
        cancelCut()
    }

    SilicaListView {
        id: nodeList
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.topMargin: page.topPanelHeight
        anchors.bottomMargin: page.bottomPanelHeight + page.variantBarHeight
        model: page.nodes
        spacing: Theme.paddingMedium
        clip: true

        PullDownMenu {
            MenuItem {
                text: qsTr("Selection Mode")
                visible: !page.selectionMode && !page.cutPending
                onClicked: page.enterSelectionMode()
            }
            MenuItem {
                text: qsTr("Leave Selection Mode")
                visible: page.selectionMode
                onClicked: page.leaveSelectionMode()
            }
        }

        PushUpMenu {
            MenuItem {
                text: qsTr("Selection Mode")
                visible: !page.selectionMode && !page.cutPending
                onClicked: page.enterSelectionMode()
            }
        }

        header: Column {
            width: nodeList.width

            PageHeader {
                width: parent.width
                title: qsTr("Selection prototype")
                description: page.selectionMode
                             ? qsTr("Tap rows to select or clear them")
                             : qsTr("Pull down for Selection Mode")
            }

        }

        delegate: ListItem {
            id: row
            width: nodeList.width
            contentHeight: rowContent.implicitHeight + Theme.paddingMedium * 2
            openMenuOnPressAndHold: !page.selectionMode && !page.cutPending

            onClicked: {
                if (page.selectionMode) {
                    page.toggleSelection(modelData.id)
                }
            }

            menu: ContextMenu {
                hasContent: !page.selectionMode && !page.cutPending
                MenuItem {
                    text: qsTr("Select")
                    onClicked: page.enterSelectionMode(modelData.id)
                }
            }

            Rectangle {
                anchors.fill: parent
                color: page.selectedIds.indexOf(modelData.id) !== -1
                       ? Theme.rgba(Theme.highlightBackgroundColor, 0.35)
                       : Theme.rgba(Theme.highlightBackgroundColor, 0.1)
            }

            Column {
                id: rowContent
                x: Theme.paddingLarge
                y: Theme.paddingMedium
                width: row.width - Theme.paddingLarge * 2
                spacing: Theme.paddingSmall

                Label {
                    width: parent.width
                    text: modelData.title
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    font.pixelSize: Theme.fontSizeLarge
                    color: Theme.highlightColor
                }
                Label {
                    width: parent.width
                    text: modelData.description
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    font.pixelSize: Theme.fontSizeSmall
                    color: Theme.primaryColor
                }
                Label {
                    width: parent.width
                    text: modelData.children === 1
                          ? qsTr("1 child")
                          : qsTr("%1 children").arg(modelData.children)
                    font.pixelSize: Theme.fontSizeSmall
                    color: Theme.secondaryColor
                }
            }
        }

        footer: Item {
            width: nodeList.width
            height: Theme.paddingLarge
        }

        VerticalScrollDecorator { }
    }

    Rectangle {
        id: topPanel
        anchors.top: parent.top
        width: parent.width
        height: page.topPanelHeight
        visible: height > 0
        color: Theme.rgba(Theme.highlightBackgroundColor, 0.12)

        Row {
            anchors.fill: parent
            anchors.leftMargin: Theme.paddingMedium
            anchors.rightMargin: Theme.paddingMedium

            Label {
                width: parent.width * (page.cutPending ? 0.48 : 0.55)
                height: parent.height
                verticalAlignment: Text.AlignVCenter
                text: page.cutPending
                      ? qsTr("%1 cut").arg(page.pendingCutCount)
                      : qsTr("%1 selected").arg(page.selectedIds.length)
                truncationMode: TruncationMode.Fade
            }
            Button {
                width: parent.width * (page.cutPending ? 0.26 : 0.45)
                text: page.cutPending ? qsTr("Paste") : qsTr("Cut")
                enabled: page.cutPending || page.selectedIds.length > 0
                onClicked: page.cutPending ? page.finishPastePreview() : page.stageCut()
            }
            Button {
                width: parent.width * 0.26
                visible: page.cutPending
                text: qsTr("Cancel")
                onClicked: page.cancelCut()
            }
        }
    }

    MoveActionsOverlay {
        id: moveActionsOverlay
        isSelectionModeActive: page.variant === 2 && page.selectionMode
        isCutPending: page.variant === 2 && page.cutPending
        cutEnabled: page.selectedIds.length > 0
        cancelEnabled: page.cutPending
        moveUpEnabled: page.canMove("up")
        moveTopEnabled: page.canMove("top")
        moveDownEnabled: page.canMove("down")
        moveBottomEnabled: page.canMove("bottom")
        onMoveRequested: page.moveSelection(direction)
        onCutRequested: page.stageCut()
        onPasteRequested: page.finishPastePreview()
        onCancelRequested: page.cancelCut()
        onDismissed: {
            if (page.cutPending) {
                page.cancelCut()
            } else {
                page.leaveSelectionMode()
            }
        }
    }

    Rectangle {
        id: selectionCountBadge
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: Theme.paddingMedium
        anchors.leftMargin: Theme.paddingMedium
        width: selectionCountLabel.implicitWidth + Theme.paddingMedium * 2
        height: selectionCountLabel.implicitHeight + Theme.paddingSmall * 2
        radius: Theme.paddingSmall
        color: Theme.rgba(Theme.overlayBackgroundColor, 0.72)
        visible: page.variant === 2 && (page.selectionMode || page.cutPending)
        z: 2

        Label {
            id: selectionCountLabel
            anchors.centerIn: parent
            text: page.cutPending
                  ? qsTr("%1 cut").arg(page.pendingCutCount)
                  : qsTr("%1 selected").arg(page.selectedIds.length)
            color: Theme.primaryColor
        }
    }

    Rectangle {
        id: bottomPanel
        anchors.bottom: parent.bottom
        anchors.bottomMargin: page.variantBarHeight
        width: parent.width
        height: page.bottomPanelHeight
        visible: height > 0
        color: Theme.rgba(Theme.highlightBackgroundColor, 0.12)

        Column {
            anchors.fill: parent

            Row {
                width: parent.width
                height: page.controlHeight
                visible: page.selectionMode

                Repeater {
                    model: [
                        { label: qsTr("Top"), icon: "image://theme/icon-m-page-up", direction: "top" },
                        { label: qsTr("Up"), icon: "image://theme/icon-m-up", direction: "up" },
                        { label: qsTr("Down"), icon: "image://theme/icon-m-down", direction: "down" },
                        { label: qsTr("Bottom"), icon: "image://theme/icon-m-page-down", direction: "bottom" }
                    ]
                    Button {
                        width: parent.width / 4
                        text: ""
                        icon.source: modelData.icon
                        Accessible.name: modelData.label
                        enabled: page.canMove(modelData.direction)
                        onClicked: page.moveSelection(modelData.direction)
                    }
                }
            }

            Row {
                width: parent.width
                height: page.controlHeight
                visible: page.selectionMode || page.cutPending

                Label {
                    width: parent.width * 0.48
                    height: parent.height
                    verticalAlignment: Text.AlignVCenter
                    text: page.cutPending
                          ? qsTr("%1 cut").arg(page.pendingCutCount)
                          : qsTr("%1 selected").arg(page.selectedIds.length)
                    truncationMode: TruncationMode.Fade
                }
                Button {
                    width: parent.width * 0.26
                    text: page.cutPending ? qsTr("Paste") : qsTr("Cut")
                    enabled: page.cutPending || page.selectedIds.length > 0
                    onClicked: page.cutPending ? page.finishPastePreview() : page.stageCut()
                }
                Button {
                    width: parent.width * 0.26
                    text: page.cutPending ? qsTr("Cancel") : qsTr("Done")
                    onClicked: page.cutPending ? page.cancelCut() : page.leaveSelectionMode()
                }
            }
        }
    }

    Rectangle {
        id: variantBar
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: page.variantBarHeight
        color: Theme.highlightBackgroundColor
        z: 2

        Row {
            anchors.fill: parent

            Repeater {
                model: [qsTr("A · Panels"), qsTr("B · Bottom"), qsTr("C · Side controls")]

                Rectangle {
                    width: parent.width / 3
                    height: parent.height
                    color: page.variant === index ? Theme.highlightColor : "transparent"

                    Text {
                        anchors.centerIn: parent
                        text: modelData
                        color: page.variant === index ? Theme.primaryColor : Theme.secondaryColor
                        font.pixelSize: Theme.fontSizeTiny
                    }

                    MouseArea {
                        anchors.fill: parent
                        onClicked: page.variant = index
                    }
                }
            }
        }
    }
}
