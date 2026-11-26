import QtQuick 2.0
import Sailfish.Silica 1.0

ComboBox {
    menu: ContextMenu {
        MenuItem { text: qsTr("Keep in place") }
        MenuItem { text: qsTr("Move to end") }
        MenuItem { text: qsTr("Delete") }
    }
}
