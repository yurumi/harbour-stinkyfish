import QtQuick 2.0
import Sailfish.Silica 1.0

import "../components"
import "../delegates"
import "../application-settings/SearchScope.js" as SearchScope

Page {
    id: nodeSearchPage

    property int anchorNodeId: -1
    property var launchNodePage: null
    property bool isSearchSelectionMode: false
    property var selectedSearchNodeIds: []
    property int selectedSearchScopeIndex: SearchScope.indexOf(
                                               SearchScope.ALL_NODES
                                           )
    property string searchQuery: ""
    property var searchQueryField: null
    property int searchRequestId: 0
    property bool hasActiveCriteria: false
    property bool searchCompleted: false
    property string searchError: ""
    property var searchResultRows: []
    property var selectedNodeTypes: []
    property var selectedPriorities: []
    property string selectedDateOperator: ""
    property string dueDateStart: ""
    property string dueDateEnd: ""
    property string dateValidationError: ""
    property int searchResultCount: 0
    property int nextSearchResultsOffset: 0
    property var searchGroupTitlesByKey: ({})
    property bool hasMoreSearchResults: false
    property bool isLoadingMoreResults: false
    readonly property int searchBatchSize: 50
    readonly property var searchScopes: SearchScope.values
    readonly property var priorityOptions: [
        { "label": qsTr("LOW"), "value": 1 },
        { "label": qsTr("MEDIUM"), "value": 2 },
        { "label": qsTr("HIGH"), "value": 3 }
    ]
    readonly property var dateOperators: ["", "before", "after", "between"]

    onStatusChanged: {
        if (status === PageStatus.Active && searchQueryField) {
            searchQueryField.forceActiveFocus()
        }
    }

    Component.onCompleted: loadDefaultSearchScope()

    RemorsePopup {
        id: bulkDeleteRemorse
    }

    function scheduleSearch() {
        if (isSearchSelectionMode) {
            return
        }
        searchRequestId++
        searchDebounceTimer.stop()
        searchResultRows = []
        searchResultCount = 0
        nextSearchResultsOffset = 0
        searchGroupTitlesByKey = ({})
        hasMoreSearchResults = false
        isLoadingMoreResults = false
        searchCompleted = false
        searchError = ""

        hasActiveCriteria = searchQuery.trim().length >= 2
                            || selectedNodeTypes.length > 0
                            || selectedPriorities.length > 0
                            || selectedDateOperator.length > 0
        dateValidationError = dueDateValidationMessage()
        if (dateValidationError.length > 0) {
            searchCompleted = true
        } else if (hasActiveCriteria) {
            searchDebounceTimer.start()
        }
    }

    function loadDefaultSearchScope() {
        var result = appWindow.readApplicationSettings()
        if (!result || result.success !== true) {
            searchError = result && result.error
                    ? result.error : qsTr("Could not load search preferences")
            return
        }

        var savedScope = result.settings.default_search_scope
        var scopeIndex = SearchScope.indexOf(savedScope)
        if (scopeIndex >= 0) {
            selectedSearchScopeIndex = scopeIndex
        }
        if (result.warning) {
            searchError = result.warning
        }
    }

    function isValidIsoDate(value) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) {
            return false
        }

        var year = Number(value.slice(0, 4))
        var month = Number(value.slice(5, 7))
        var day = Number(value.slice(8, 10))
        if (year < 1 || month < 1 || month > 12 || day < 1) {
            return false
        }

        var daysInMonth = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        var isLeapYear = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0)
        if (month === 2 && isLeapYear) {
            daysInMonth[1] = 29
        }
        return day <= daysInMonth[month - 1]
    }

    function dateFromIso(value) {
        if (!isValidIsoDate(value)) {
            return new Date()
        }
        return new Date(
            Number(value.slice(0, 4)),
            Number(value.slice(5, 7)) - 1,
            Number(value.slice(8, 10))
        )
    }

    function isoDateFromDate(value) {
        var month = value.getMonth() + 1
        var day = value.getDate()
        return value.getFullYear() + "-"
                + (month < 10 ? "0" : "") + month + "-"
                + (day < 10 ? "0" : "") + day
    }

    function displayDueDate(value) {
        return isValidIsoDate(value)
                ? dateFromIso(value).toLocaleDateString()
                : qsTr("Choose date")
    }

    function dueDateValidationMessage() {
        if (selectedDateOperator.length === 0) {
            return ""
        }
        if (!isValidIsoDate(dueDateStart)) {
            return qsTr("Choose a date before searching.")
        }
        if (selectedDateOperator !== "between") {
            return ""
        }
        if (!isValidIsoDate(dueDateEnd)) {
            return qsTr("Choose an end date before searching.")
        }
        if (dueDateStart > dueDateEnd) {
            return qsTr("Start date must be on or before end date.")
        }
        return ""
    }

    function handleDateOperatorChanged(operatorIndex) {
        selectedDateOperator = dateOperators[operatorIndex]
        scheduleSearch()
    }

    function handleDueDateInputChanged(fieldName, value) {
        if (fieldName === "start") {
            dueDateStart = value
        } else {
            dueDateEnd = value
        }
        scheduleSearch()
    }

    function openDueDatePicker(fieldName) {
        var currentValue = fieldName === "start" ? dueDateStart : dueDateEnd
        var dialog = pageStack.push(dueDatePickerDialogComponent, {
            "date": dateFromIso(currentValue)
        })
        dialog.accepted.connect(function () {
            nodeSearchPage.handleDueDateInputChanged(
                fieldName,
                nodeSearchPage.isoDateFromDate(dialog.date)
            )
        })
    }

    function toggleNodeType(nodeType) {
        var updatedNodeTypes = selectedNodeTypes.slice()
        var selectedIndex = updatedNodeTypes.indexOf(nodeType)
        if (selectedIndex === -1) {
            updatedNodeTypes.push(nodeType)
        } else {
            updatedNodeTypes.splice(selectedIndex, 1)
        }
        selectedNodeTypes = updatedNodeTypes
        scheduleSearch()
    }

    function openNodeTypeFilterPage() {
        pageStack.push(Qt.resolvedUrl("NodeTypeFilterPage.qml"), {
            "searchPage": nodeSearchPage
        })
    }

    function togglePriority(priorityValue) {
        var updatedPriorities = selectedPriorities.slice()
        var selectedIndex = updatedPriorities.indexOf(priorityValue)
        if (selectedIndex === -1) {
            updatedPriorities.push(priorityValue)
        } else {
            updatedPriorities.splice(selectedIndex, 1)
        }
        selectedPriorities = updatedPriorities
        scheduleSearch()
    }

    function searchResultGroupInfo(result) {
        var parentPath = result.parent_path || []
        var groupKey = ""
        var groupTitle = ""

        for (var parentIndex = 0; parentIndex < parentPath.length; parentIndex++) {
            var parentNode = parentPath[parentIndex]
            groupKey += "/" + parentNode.id
            groupTitle += (groupTitle.length > 0 ? " → " : "") + parentNode.title
        }

        return { "key": groupKey, "title": groupTitle }
    }

    function addSearchGroupMetadata(resultRows) {
        var groupedRows = []
        var groupTitles = {}
        for (var existingKey in searchGroupTitlesByKey) {
            groupTitles[existingKey] = searchGroupTitlesByKey[existingKey]
        }

        for (var rowIndex = 0; rowIndex < resultRows.length; rowIndex++) {
            var result = resultRows[rowIndex]
            var groupInfo = searchResultGroupInfo(result)
            groupTitles[groupInfo.key] = groupInfo.title
            groupedRows.push({
                "node": result.node,
                "parent_path": result.parent_path || [],
                "searchGroupKey": groupInfo.key
            })
        }
        searchGroupTitlesByKey = groupTitles
        return groupedRows
    }

    function appendSearchBatch(batchRows, appendResults) {
        var groupedRows = addSearchGroupMetadata(batchRows)
        searchResultRows = appendResults
                            ? searchResultRows.concat(groupedRows)
                            : groupedRows
    }

    function handleSearchResponse(response, requestId, appendResults) {
        if (requestId !== searchRequestId) {
            return
        }
        isLoadingMoreResults = false
        if (!response || response.success !== true) {
            searchError = response && response.error
                          ? response.error : qsTr("Search failed.")
            searchCompleted = true
            return
        }

        var result = response.search || {}
        appendSearchBatch(result.results || [], appendResults)
        nextSearchResultsOffset = searchResultRows.length
        hasMoreSearchResults = result.has_more === true
        searchResultCount = result.total || 0
        searchCompleted = true
    }

    function runSearch(appendResults) {
        if (isSearchSelectionMode || !hasActiveCriteria
                || dateValidationError.length > 0) {
            return
        }
        var requestId = searchRequestId
        var requestedOffset = appendResults ? nextSearchResultsOffset : 0
        isLoadingMoreResults = appendResults
        searchError = ""
        var criteria = {
            "anchor_id": anchorNodeId,
            "scope": searchScopes[selectedSearchScopeIndex],
            "query": searchQuery.trim(),
            "node_types": selectedNodeTypes,
            "priorities": selectedPriorities,
            "date_start": dueDateStart.trim(),
            "date_end": dueDateEnd.trim(),
            "offset": requestedOffset,
            "query_batch_size": searchBatchSize
        }
        if (selectedDateOperator.length > 0) {
            criteria.date_operator = selectedDateOperator
        }
        appWindow.searchNodes(criteria, function (response) {
            nodeSearchPage.handleSearchResponse(response, requestId, appendResults)
        })
    }

    function loadMoreResults() {
        if (isSearchSelectionMode || !hasMoreSearchResults || isLoadingMoreResults) {
            return
        }
        runSearch(true)
    }

    function enterSearchSelectionMode(nodeId) {
        searchDebounceTimer.stop()
        searchRequestId++
        isLoadingMoreResults = false
        isSearchSelectionMode = true
        selectedSearchNodeIds = [nodeId]
    }

    function toggleSearchNodeSelection(nodeId) {
        var updatedSelection = selectedSearchNodeIds.slice()
        var selectedIndex = updatedSelection.indexOf(nodeId)
        if (selectedIndex === -1) {
            updatedSelection.push(nodeId)
        } else {
            updatedSelection.splice(selectedIndex, 1)
        }
        selectedSearchNodeIds = updatedSelection
    }

    function exitSearchSelectionMode() {
        isSearchSelectionMode = false
        selectedSearchNodeIds = []
    }

    function normalizedSelectedSearchNodeIds() {
        var normalizedIds = []
        for (var rowIndex = 0; rowIndex < searchResultRows.length; rowIndex++) {
            var result = searchResultRows[rowIndex]
            var nodeId = result.node.id
            if (selectedSearchNodeIds.indexOf(nodeId) === -1) {
                continue
            }

            var hasSelectedAncestor = false
            var parentPath = result.parent_path || []
            for (var parentIndex = 0; parentIndex < parentPath.length; parentIndex++) {
                if (selectedSearchNodeIds.indexOf(parentPath[parentIndex].id) !== -1) {
                    hasSelectedAncestor = true
                    break
                }
            }
            if (!hasSelectedAncestor) {
                normalizedIds.push(nodeId)
            }
        }
        return normalizedIds
    }

    function cutSelectedSearchNodes() {
        var nodeIds = normalizedSelectedSearchNodeIds()
        if (nodeIds.length === 0) {
            return
        }
        if (!launchNodePage) {
            searchError = qsTr("Could not return to the page that launched Search.")
            searchCompleted = true
            return
        }

        appWindow.pendingCutNodeIds = nodeIds
        appWindow.state = "CUT_PENDING"
        isSearchSelectionMode = false
        selectedSearchNodeIds = []
        pageStack.pop(launchNodePage, PageStackAction.Immediate)
    }

    function deleteSelectedSearchNodes() {
        var nodeIds = normalizedSelectedSearchNodeIds()
        if (nodeIds.length === 0) {
            return
        }

        var result = appWindow.deleteNodes(nodeIds)
        if (result && result.success === true) {
            isSearchSelectionMode = false
            selectedSearchNodeIds = []
            scheduleSearch()
        } else {
            searchError = qsTr("Delete failed: %1").arg(
                              result && result.error
                              ? result.error : qsTr("Unknown error")
                          )
            searchCompleted = true
        }
    }

    function handleSearchResultDelete(row) {
        var result = appWindow.deleteNodes(row.nodeData.id)
        if (result && result.success === true) {
            scheduleSearch()
        } else {
            row.actionError = qsTr("Delete failed: %1").arg(
                                  result && result.error
                                  ? result.error : qsTr("Unknown error")
                              )
        }
    }

    function openSearchResult(result) {
        if (!result || !result.node || result.node.id <= 0) {
            showSearchResultNavigationError()
            return
        }
        rebuildSearchResultStack(result.parent_path || [], result.node.id)
    }

    function showSearchResultNavigationError() {
        searchError = qsTr("Could not open this search result.")
        searchCompleted = true
    }

    function rebuildSearchResultStack(parentPath, resultNodeId) {
        var rootPage = pageStack.find(function (page) {
            return page.parentNodeId === 0
        })
        if (!rootPage) {
            showSearchResultNavigationError()
            return
        }

        pageStack.pop(rootPage, PageStackAction.Immediate)
        for (var parentIndex = 0; parentIndex < parentPath.length; parentIndex++) {
            pageStack.push(Qt.resolvedUrl("NodePage.qml"), {
                "parentNodeId": parentPath[parentIndex].id
            }, PageStackAction.Immediate)
        }
        pageStack.push(Qt.resolvedUrl("NodePage.qml"), {
            "parentNodeId": resultNodeId
        }, PageStackAction.Immediate)
    }

    Timer {
        id: searchDebounceTimer
        interval: 100
        repeat: false
        onTriggered: nodeSearchPage.runSearch(false)
    }

    Component {
        id: dueDatePickerDialogComponent

        DatePickerDialog { }
    }

    SilicaListView {
        id: searchResultsList
        anchors.fill: parent
        model: nodeSearchPage.searchResultRows
        spacing: 0

        header: Component {
            Column {
            id: searchControls
            width: searchResultsList.width

            PageHeader {
                title: qsTr("Search")
            }

            ComboBox {
                id: scopeCombo
                width: parent.width
                label: qsTr("Search scope")
                currentIndex: nodeSearchPage.selectedSearchScopeIndex
                enabled: !nodeSearchPage.isSearchSelectionMode

                menu: ContextMenu {
                    MenuItem { text: qsTr("All nodes") }
                    MenuItem { text: qsTr("Current subtree") }
                    MenuItem { text: qsTr("Current level") }
                }

                onCurrentIndexChanged: {
                    nodeSearchPage.selectedSearchScopeIndex = currentIndex
                    nodeSearchPage.scheduleSearch()
                }
            }

            ExpandingSection {
                title: qsTr("Filters")
                expanded: false
                enabled: !nodeSearchPage.isSearchSelectionMode
                content.sourceComponent: Component {
                    Column {
                        width: parent.width

                        SectionHeader {
                            text: qsTr("Node type")
                        }

                        Button {
                            width: parent.width
                            text: nodeSearchPage.selectedNodeTypes.length === 0
                                  ? qsTr("Choose node types")
                                  : qsTr("%1 node types selected").arg(
                                        nodeSearchPage.selectedNodeTypes.length
                                    )
                            onClicked: nodeSearchPage.openNodeTypeFilterPage()
                        }

                        SectionHeader {
                            text: qsTr("Priority")
                        }

                        Repeater {
                            model: nodeSearchPage.priorityOptions

                            delegate: TextSwitch {
                                width: parent.width
                                text: modelData.label
                                checked: nodeSearchPage.selectedPriorities.indexOf(
                                             modelData.value
                                         ) !== -1
                                onClicked: nodeSearchPage.togglePriority(modelData.value)
                            }
                        }

                        SectionHeader {
                            text: qsTr("Due date")
                        }

                        ComboBox {
                            id: dueDateOperatorCombo
                            width: parent.width
                            label: qsTr("Date condition")
                            currentIndex: 0

                            menu: ContextMenu {
                                MenuItem { text: qsTr("No date filter") }
                                MenuItem { text: qsTr("Before") }
                                MenuItem { text: qsTr("After") }
                                MenuItem { text: qsTr("Between") }
                            }

                            onCurrentIndexChanged: nodeSearchPage.handleDateOperatorChanged(
                                                       currentIndex
                                                   )
                        }

                        ValueButton {
                            width: parent.width
                            visible: nodeSearchPage.selectedDateOperator.length > 0
                            label: nodeSearchPage.selectedDateOperator === "between"
                                   ? qsTr("Start date") : qsTr("Date")
                            value: nodeSearchPage.displayDueDate(nodeSearchPage.dueDateStart)
                            onClicked: nodeSearchPage.openDueDatePicker("start")
                        }

                        ValueButton {
                            width: parent.width
                            visible: nodeSearchPage.selectedDateOperator === "between"
                            label: qsTr("End date")
                            value: nodeSearchPage.displayDueDate(nodeSearchPage.dueDateEnd)
                            onClicked: nodeSearchPage.openDueDatePicker("end")
                        }

                        Label {
                            x: Theme.horizontalPageMargin
                            width: parent.width - Theme.horizontalPageMargin * 2
                            visible: nodeSearchPage.dateValidationError.length > 0
                            color: Theme.errorColor
                            wrapMode: Text.WordWrap
                            text: nodeSearchPage.dateValidationError
                        }

                    }
                }
            }

            TextField {
                id: queryField
                width: parent.width
                label: qsTr("Query")
                placeholderText: qsTr("Search nodes")
                enabled: !nodeSearchPage.isSearchSelectionMode
                text: nodeSearchPage.searchQuery
                onTextChanged: {
                    nodeSearchPage.searchQuery = text
                    nodeSearchPage.scheduleSearch()
                }
                Component.onCompleted: {
                    nodeSearchPage.searchQueryField = queryField
                    if (nodeSearchPage.status === PageStatus.Active) {
                        queryField.forceActiveFocus()
                    }
                }
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - Theme.horizontalPageMargin * 2
                wrapMode: Text.WordWrap
                visible: !nodeSearchPage.hasActiveCriteria
                         || nodeSearchPage.searchCompleted
                         || nodeSearchPage.dateValidationError.length > 0
                text: nodeSearchPage.dateValidationError.length > 0
                      ? nodeSearchPage.dateValidationError
                      : nodeSearchPage.searchError.length > 0
                      ? nodeSearchPage.searchError
                      : !nodeSearchPage.hasActiveCriteria
                        ? qsTr("Enter at least two characters or select a filter.")
                        : qsTr("%1 matches").arg(nodeSearchPage.searchResultCount)
            }

            }
        }

        section.property: "searchGroupKey"
        section.criteria: ViewSection.FullString
        section.delegate: Component {
            Label {
                x: Theme.horizontalPageMargin
                width: searchResultsList.width - Theme.horizontalPageMargin * 2
                height: section.length > 0
                        ? implicitHeight + Theme.paddingMedium : 0
                text: nodeSearchPage.searchGroupTitlesByKey[section] || ""
                color: Theme.secondaryColor
                font.pixelSize: Theme.fontSizeSmall
                wrapMode: Text.WordWrap
            }
        }

        delegate: NodeRow {
            id: searchNodeRow
            width: searchResultsList.width
            nodeData: modelData.node
            property var searchResult: modelData
            selectionMode: nodeSearchPage.isSearchSelectionMode
            selected: nodeSearchPage.selectedSearchNodeIds.indexOf(
                          nodeData.id
                      ) !== -1
            cutPendingMode: false
            onOpenRequested: nodeSearchPage.openSearchResult(searchResult)
            onDeleteRequested: nodeSearchPage.handleSearchResultDelete(searchNodeRow)
            onSelectionToggleRequested: nodeSearchPage.toggleSearchNodeSelection(
                                            nodeData.id
                                        )
            onSelectionModeRequested: nodeSearchPage.enterSearchSelectionMode(
                                          nodeData.id
                                      )
        }

        footer: Component {
            Button {
                width: searchResultsList.width
                visible: nodeSearchPage.hasMoreSearchResults
                         && !nodeSearchPage.isSearchSelectionMode
                enabled: !nodeSearchPage.isLoadingMoreResults
                text: nodeSearchPage.isLoadingMoreResults
                      ? qsTr("Loading…") : qsTr("Load more")
                onClicked: nodeSearchPage.loadMoreResults()
            }
        }

        VerticalScrollDecorator { }
    }

    MoveActionsOverlay {
        id: searchSelectionOverlay
        isSearchSelectionMode: nodeSearchPage.isSearchSelectionMode
        cutEnabled: nodeSearchPage.normalizedSelectedSearchNodeIds().length > 0
        deleteEnabled: nodeSearchPage.normalizedSelectedSearchNodeIds().length > 0
        selectionCount: nodeSearchPage.normalizedSelectedSearchNodeIds().length
        onCutRequested: nodeSearchPage.cutSelectedSearchNodes()
        onDeleteRequested: bulkDeleteRemorse.execute(
                               qsTr("Deleting"),
                               function () {
                                   nodeSearchPage.deleteSelectedSearchNodes()
                               }
                           )
        onCancelRequested: nodeSearchPage.exitSearchSelectionMode()
        onDismissed: nodeSearchPage.exitSearchSelectionMode()
    }
}
