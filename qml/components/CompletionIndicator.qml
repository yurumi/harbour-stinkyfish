import QtQuick 2.0
import Sailfish.Silica 1.0

Item {
    id: indicator

    property real progress: 0
    property bool progressReady: false
    property bool completionStateInitialized: false
    property bool previousIsComplete: false
    property color completionColor: "#4CAF50"

    readonly property bool isComplete: progressReady && progress >= 1

    visible: isComplete

    onProgressReadyChanged: {
        if (progressReady) {
            if (!completionStateInitialized) {
                initialStateTimer.restart()
            }
        } else {
            initialStateTimer.stop()
            if (completionStateInitialized && previousIsComplete) {
                stopCelebration()
            }
            completionStateInitialized = false
            previousIsComplete = false
        }
    }

    onProgressChanged: syncCompletionState()

    Component.onCompleted: {
        if (progressReady && !completionStateInitialized) {
            initialStateTimer.start()
        }
    }

    function syncCompletionState() {
        if (!progressReady) {
            return
        }
        if (!completionStateInitialized) {
            initialStateTimer.restart()
            return
        }

        var isNowComplete = progress >= 1
        if (isNowComplete === previousIsComplete) {
            return
        }

        previousIsComplete = isNowComplete
        if (isNowComplete) {
            celebrateCompletion()
        } else {
            stopCelebration()
        }
    }

    function celebrateCompletion() {
        badgePulse.restart()
        for (var index = 0; index < sparkles.count; index++) {
            var sparkle = sparkles.itemAt(index)
            if (sparkle) {
                sparkle.play()
            }
        }
    }

    function stopCelebration() {
        badgePulse.stop()
        completionBadge.scale = 1
        for (var index = 0; index < sparkles.count; index++) {
            var sparkle = sparkles.itemAt(index)
            if (sparkle) {
                sparkle.stop()
            }
        }
    }

    Timer {
        id: initialStateTimer
        interval: 0
        repeat: false
        onTriggered: {
            indicator.previousIsComplete = indicator.progress >= 1
            indicator.completionStateInitialized = true
        }
    }

    Rectangle {
        id: completionBadge
        anchors.centerIn: parent
        width: Theme.iconSizeMedium
        height: width
        radius: width / 2
        color: indicator.completionColor

        Label {
            anchors.centerIn: parent
            text: "✓"
            color: "#FFFFFF"
            font.pixelSize: Theme.fontSizeMedium
            font.bold: true
        }
    }

    Repeater {
        id: sparkles
        model: 6

        delegate: Text {
            id: sparkle
            property real angle: index * Math.PI / 3 - Math.PI / 2
            property real orbitRadius: 0
            x: indicator.width / 2 + Math.cos(angle) * orbitRadius - width / 2
            y: indicator.height / 2 + Math.sin(angle) * orbitRadius - height / 2
            text: "✦"
            color: indicator.completionColor
            font.pixelSize: Theme.fontSizeTiny
            opacity: 0
            scale: 0.4

            function play() {
                orbitRadius = indicator.width * 0.24
                opacity = 0
                scale = 0.4
                sparkleAnimation.restart()
            }

            function stop() {
                sparkleAnimation.stop()
                opacity = 0
                scale = 0.4
            }

            SequentialAnimation {
                id: sparkleAnimation

                PauseAnimation {
                    duration: index * 30
                }

                ParallelAnimation {
                    NumberAnimation {
                        target: sparkle
                        property: "orbitRadius"
                        to: indicator.width * 0.43
                        duration: 420
                        easing.type: Easing.OutCubic
                    }
                    NumberAnimation {
                        target: sparkle
                        property: "opacity"
                        from: 0
                        to: 0.9
                        duration: 100
                    }
                    NumberAnimation {
                        target: sparkle
                        property: "scale"
                        from: 0.4
                        to: 1
                        duration: 220
                        easing.type: Easing.OutBack
                    }
                }

                NumberAnimation {
                    target: sparkle
                    property: "opacity"
                    to: 0
                    duration: 260
                }
            }
        }
    }

    SequentialAnimation {
        id: badgePulse

        NumberAnimation {
            target: completionBadge
            property: "scale"
            from: 0.65
            to: 1.2
            duration: 180
            easing.type: Easing.OutBack
        }
        NumberAnimation {
            target: completionBadge
            property: "scale"
            to: 1
            duration: 180
            easing.type: Easing.OutCubic
        }
    }
}
