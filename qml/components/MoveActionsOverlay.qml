import QtQuick 2.0
import Sailfish.Silica 1.0

DockedPanel {
    id: overlay

    property bool isSelectionModeActive: false
    property bool isCutPending: false
    property bool isSearchSelectionMode: false
    property bool cutEnabled: false
    property bool deleteEnabled: false
    property bool cancelEnabled: false
    property int selectionCount: 0
    property bool moveTopEnabled: false
    property bool moveUpEnabled: false
    property bool moveDownEnabled: false
    property bool moveBottomEnabled: false
    readonly property string selectionCountText: isCutPending
                                                  ? qsTr("%1 cut").arg(selectionCount)
                                                  : qsTr("%1 selected").arg(selectionCount)
    signal moveRequested(string direction)
    signal cutRequested()
    signal deleteRequested()
    signal pasteRequested()
    signal cancelRequested()
    signal dismissed()

    function syncVisibility() {
        if (isSelectionModeActive || isCutPending || isSearchSelectionMode) {
            show()
        } else {
            hide()
        }
    }

    width: 200 * Theme.pixelRatio
    anchors.top: parent.top
    anchors.topMargin: Theme.itemSizeLarge
    anchors.bottom: parent.bottom
    anchors.bottomMargin: Theme.itemSizeSmall + Theme.paddingSmall
    dock: Dock.Right

    Component.onCompleted: syncVisibility()
    onIsSelectionModeActiveChanged: syncVisibility()
    onIsCutPendingChanged: syncVisibility()
    onIsSearchSelectionModeChanged: syncVisibility()

    onOpenChanged: {
        if (!open && (isSelectionModeActive || isCutPending
                      || isSearchSelectionMode)) {
            dismissed()
        }
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.rgba(Theme.overlayBackgroundColor, 0.5)
    }

    MouseArea {
        anchors.fill: parent
        z: 0
        property real pressX: 0
        property real pressY: 0
        property bool gestureHandled: false

        onPressed: {
            pressX = mouse.x
            pressY = mouse.y
            gestureHandled = false
        }

        onPositionChanged: {
            var horizontalDistance = mouse.x - pressX
            var verticalDistance = mouse.y - pressY
            if (!gestureHandled && horizontalDistance > Theme.itemSizeSmall
                    && horizontalDistance > Math.abs(verticalDistance)) {
                gestureHandled = true
                mouse.accepted = true
                overlay.hide()
            }
        }
    }

    Item {
        id: swipeHint
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: Theme.paddingSmall
        width: hintContent.width
        height: hintContent.height
        z: 1

        Column {
            id: hintContent
            anchors.centerIn: parent
            spacing: 0

            Icon {
                anchors.horizontalCenter: parent.horizontalCenter
                source: "image://theme/icon-m-gesture"
                width: Theme.iconSizeLarge
                height: Theme.iconSizeLarge
                opacity: 0.45
            }

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: qsTr("Swipe to exit")
                font.pixelSize: Theme.fontSizeTiny
                color: Theme.secondaryColor
                opacity: 0.75
            }
        }

        MouseArea {
            anchors.fill: parent
            z: 2
            property real pressX: 0
            property real pressY: 0
            property bool gestureHandled: false

            onPressed: {
                pressX = mouse.x
                pressY = mouse.y
                gestureHandled = false
            }

            onPositionChanged: {
                var horizontalDistance = mouse.x - pressX
                var verticalDistance = mouse.y - pressY
                if (!gestureHandled && horizontalDistance > Theme.itemSizeSmall
                        && horizontalDistance > Math.abs(verticalDistance)) {
                    gestureHandled = true
                    overlay.hide()
                }
            }
        }
    }

    Column {
        anchors.centerIn: parent
        spacing: Theme.paddingMedium
        visible: overlay.isSelectionModeActive
        z: 1

        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-m-page-up"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            enabled: overlay.moveTopEnabled
            Accessible.name: qsTr("Top")
            onClicked: overlay.moveRequested("top")
        }
        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-m-up"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            enabled: overlay.moveUpEnabled
            Accessible.name: qsTr("Up")
            onClicked: overlay.moveRequested("up")
        }

        Rectangle {
            width: Theme.itemSizeExtraLarge * 1.2
            height: normalSelectionCountLabel.implicitHeight + Theme.paddingSmall * 2
            radius: Theme.paddingSmall
            color: Theme.rgba(Theme.highlightBackgroundColor, 0.2)

            Label {
                id: normalSelectionCountLabel
                anchors.fill: parent
                text: overlay.selectionCountText
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.WordWrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.primaryColor
            }
        }

        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-m-down"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            enabled: overlay.moveDownEnabled
            Accessible.name: qsTr("Down")
            onClicked: overlay.moveRequested("down")
        }
        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-m-page-down"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            enabled: overlay.moveBottomEnabled
            Accessible.name: qsTr("Bottom")
            onClicked: overlay.moveRequested("bottom")
        }
    }

    IconButton {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.paddingMedium
        visible: overlay.isSelectionModeActive
        width: Theme.itemSizeExtraLarge * 1.2
        height: Theme.itemSizeExtraLarge * 1.2
        icon.source: Qt.resolvedUrl("../icons/scissors.svg")
        icon.width: Theme.iconSizeLarge
        icon.height: Theme.iconSizeLarge
        icon.fillMode: Image.PreserveAspectFit
        enabled: overlay.cutEnabled
        Accessible.name: qsTr("Cut")
        z: 1
        onClicked: overlay.cutRequested()
    }

    Column {
        anchors.centerIn: parent
        spacing: Theme.paddingMedium
        visible: overlay.isSearchSelectionMode
        z: 1

        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: Qt.resolvedUrl("../icons/scissors.svg")
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            icon.fillMode: Image.PreserveAspectFit
            enabled: overlay.cutEnabled
            Accessible.name: qsTr("Cut")
            onClicked: overlay.cutRequested()
        }

        Rectangle {
            width: Theme.itemSizeExtraLarge * 1.2
            height: searchSelectionCountLabel.implicitHeight + Theme.paddingSmall * 2
            radius: Theme.paddingSmall
            color: Theme.rgba(Theme.highlightBackgroundColor, 0.2)

            Label {
                id: searchSelectionCountLabel
                anchors.fill: parent
                text: overlay.selectionCountText
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.WordWrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.primaryColor
            }
        }

        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-m-delete"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            enabled: overlay.deleteEnabled
            Accessible.name: qsTr("Delete")
            onClicked: overlay.deleteRequested()
        }
    }

    Rectangle {
        anchors.centerIn: parent
        width: Theme.itemSizeExtraLarge * 1.2
        height: pendingCutCountLabel.implicitHeight + Theme.paddingSmall * 2
        radius: Theme.paddingSmall
        color: Theme.rgba(Theme.highlightBackgroundColor, 0.2)
        visible: overlay.isCutPending
        z: 1

        Label {
            id: pendingCutCountLabel
            anchors.fill: parent
            text: overlay.selectionCountText
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            wrapMode: Text.WordWrap
            font.pixelSize: Theme.fontSizeSmall
            color: Theme.primaryColor
        }
    }

    IconButton {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.paddingMedium
        visible: overlay.isSearchSelectionMode
        width: Theme.itemSizeExtraLarge * 1.2
        height: Theme.itemSizeExtraLarge * 1.2
        icon.source: "image://theme/icon-m-cancel"
        icon.width: Theme.iconSizeLarge
        icon.height: Theme.iconSizeLarge
        Accessible.name: qsTr("Cancel")
        z: 1
        onClicked: overlay.cancelRequested()
    }

    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Theme.paddingSmall
        spacing: Theme.paddingSmall
        visible: overlay.isCutPending
        z: 1

        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-l-clipboard"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            Accessible.name: qsTr("Paste")
            onClicked: overlay.pasteRequested()
        }
        IconButton {
            width: Theme.itemSizeExtraLarge * 1.2
            height: Theme.itemSizeExtraLarge * 1.2
            icon.source: "image://theme/icon-m-cancel"
            icon.width: Theme.iconSizeLarge
            icon.height: Theme.iconSizeLarge
            enabled: overlay.cancelEnabled
            Accessible.name: qsTr("Cancel")
            onClicked: overlay.cancelRequested()
        }
    }
}
