import QtQuick 2.0
import Sailfish.Silica 1.0

Item {
    id: row

    property var nodeData
    property Component contentComponent
    signal openRequested()

    width: parent ? parent.width : Screen.width
    height: rowShell.implicitHeight + Theme.paddingSmall

    Rectangle {
        id: rowShell
        x: Theme.paddingMedium
        width: parent.width - Theme.paddingMedium * 2
        implicitHeight: shellColumn.implicitHeight + Theme.paddingMedium * 2
        height: implicitHeight
        radius: Theme.paddingSmall
        color: Theme.rgba(Theme.secondaryColor, 0.08)

        Column {
            id: shellColumn
            x: Theme.paddingMedium
            y: Theme.paddingMedium
            width: parent.width - Theme.paddingMedium * 2
            spacing: Theme.paddingSmall

            Row {
                width: parent.width
                spacing: Theme.paddingSmall

                Label {
                    width: parent.width - typeLabel.width - parent.spacing
                    text: row.nodeData ? row.nodeData.title : ""
                    font.pixelSize: Theme.fontSizeMedium
                    truncationMode: TruncationMode.Fade
                }

                Label {
                    id: typeLabel
                    text: row.nodeData ? row.nodeData.type : ""
                    color: Theme.secondaryColor
                    font.pixelSize: Theme.fontSizeTiny
                    verticalAlignment: Text.AlignVCenter
                }
            }

            Loader {
                id: contentLoader
                width: parent.width
                sourceComponent: row.contentComponent
                property var nodeData: row.nodeData
                height: item ? item.implicitHeight : 0

                onLoaded: {
                    if (item) {
                        item.nodeData = nodeData
                    }
                }
            }

            Row {
                width: parent.width

                Label {
                    width: parent.width - openButton.width
                    text: row.nodeData
                          ? row.nodeData.childCount + (row.nodeData.childCount === 1 ? " child" : " children")
                          : ""
                    color: Theme.secondaryColor
                    font.pixelSize: Theme.fontSizeSmall
                    verticalAlignment: Text.AlignVCenter
                }

                Button {
                    id: openButton
                    text: "Open"
                    onClicked: row.openRequested()
                }
            }
        }
    }
}
