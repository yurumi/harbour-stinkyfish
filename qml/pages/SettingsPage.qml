import QtQuick 2.1
import Sailfish.Silica 1.0

import "../js/Database.js" as Database
import "../js/NodeTypeRegistry.js" as NodeTypeRegistry

Page {
    id: settingsPage

    RemorsePopup {
        id: remorseClearDatabase
    }

    SilicaFlickable {
        anchors.fill: parent
        contentWidth: width
        contentHeight: settingsColumn.height
        clip: true

        PullDownMenu {
            MenuItem {
                text: qsTr("Clear database")
                onClicked: remorseClearDatabase.execute(
                               qsTr("Database is going to be cleared"),
                               function() { Database.clear() }
                           )
            }
        }

        Column {
            id: settingsColumn
            width: parent.width

            PageHeader {
                title: qsTr("Settings")
            }

            Loader {
                width: settingsColumn.width
                source: Qt.resolvedUrl(
                            "../application-settings/ApplicationSettings.qml"
                        )
                height: item ? item.implicitHeight : 0
            }

            Repeater {
                model: NodeTypeRegistry.nodeTypeSettingsDefinitions()

                delegate: Loader {
                    width: settingsColumn.width
                    source: Qt.resolvedUrl("../" + modelData.settingsComponent)
                    height: item ? item.implicitHeight : 0
                }
            }
        }

        VerticalScrollDecorator { }
    }
}
