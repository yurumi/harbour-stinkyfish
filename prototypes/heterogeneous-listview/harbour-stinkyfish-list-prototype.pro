TARGET = harbour-stinkyfish-list-prototype

CONFIG += sailfishapp

SOURCES += ../../src/harbour-stinkyfish.cpp

OTHER_FILES += \
    qml/harbour-stinkyfish-list-prototype.qml \
    qml/prototype/PrototypePage.qml \
    qml/prototype/PrototypeRow.qml \
    qml/prototype/row-content/NoteRowContent.qml \
    qml/prototype/row-content/TodoRowContent.qml \
    qml/prototype/row-content/CalcRowContent.qml \
    qml/prototype/row-content/UnknownRowContent.qml \
    rpm/harbour-stinkyfish-list-prototype.yaml
