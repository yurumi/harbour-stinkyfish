# NOTICE:
#
# Application name defined in TARGET has a corresponding QML filename.
# If name defined in TARGET is changed, the following needs to be done
# to match new name:
#   - corresponding QML filename must be changed
#   - desktop icon filename must be changed
#   - desktop filename must be changed
#   - icon definition filename in desktop file must be changed
#   - translation filenames have to be changed

# The name of your application
TARGET = harbour-stinkyfish

CONFIG += sailfishapp

SOURCES += src/harbour-stinkyfish.cpp

OTHER_FILES += qml/harbour-stinkyfish.qml \
    qml/cover/CoverPage.qml \
    rpm/harbour-stinkyfish.changes.in \
    rpm/harbour-stinkyfish.spec \
    rpm/harbour-stinkyfish.yaml \
    translations/*.ts \
    harbour-stinkyfish.desktop

SAILFISHAPP_ICONS = 86x86 108x108 128x128 256x256

# to disable building translations every time, comment out the
# following CONFIG line
CONFIG += sailfishapp_i18n

# German translation is enabled as an example. If you aren't
# planning to localize your app, remember to comment out the
# following TRANSLATIONS line. And also do not forget to
# modify the localized app name in the the .desktop file.
TRANSLATIONS += translations/harbour-stinkyfish-de.ts

DISTFILES += \
    qml/harbour-stinkyfish.qml \
    qml/cover/CoverPage.qml \
    qml/js/Database.js \
    qml/js/NodeTypeRegistry.js \
    qml/pages/NodePage.qml \
    qml/pages/NodeSearchPage.qml \
    qml/pages/NodeTypeFilterPage.qml \
    qml/components/CompletionIndicator.qml \
    qml/components/MoveActionsOverlay.qml \
    qml/delegates/BaseNode.qml \
    qml/delegates/NodeCalcDelegate.qml \
    qml/delegates/NodeNoteDelegate.qml \
    qml/delegates/NodeTodoDelegate.qml \
    qml/delegates/NodeRow.qml \
    qml/delegates/row-content/NodeDescription.qml \
    qml/delegates/row-content/NoteRowContent.qml \
    qml/delegates/row-content/TodoRowContent.qml \
    qml/delegates/row-content/CalcRowContent.qml \
    qml/delegates/row-content/UnknownRowContent.qml \
    qml/delegates/node-forms/NoteForm.qml \
    qml/delegates/node-forms/TodoForm.qml \
    qml/delegates/node-forms/CalcForm.qml \
    qml/pages/AddNodePage.qml \
    qml/pages/EditNodePage.qml \
    qml/pages/SettingsPage.qml \
    qml/icons/scissors.svg

# Install the Python backend beside the QML assets.
python_backend.files = python/harbour_stinkyfish
python_backend.path = /usr/share/$${TARGET}/python
INSTALLS += python_backend
