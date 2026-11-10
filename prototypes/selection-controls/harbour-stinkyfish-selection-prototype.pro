TARGET = harbour-stinkyfish-selection-prototype

CONFIG += sailfishapp

SOURCES += ../../src/harbour-stinkyfish.cpp

RESOURCES += selection-controls.qrc

OTHER_FILES += \
    qml/harbour-stinkyfish-selection-prototype.qml \
    qml/prototype/SelectionPrototypePage.qml \
    qml/prototype/MoveActionsOverlay.qml \
    qml/prototype/scissors.svg \
    selection-controls.qrc \
    rpm/harbour-stinkyfish-selection-prototype.yaml \
    rpm/harbour-stinkyfish-selection-prototype.spec
