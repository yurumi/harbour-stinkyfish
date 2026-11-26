.pragma library

var KEEP_IN_PLACE = "keep"
var MOVE_TO_END = "move_to_end"
var DELETE = "delete"
var DEFAULT = DELETE
var values = [KEEP_IN_PLACE, MOVE_TO_END, DELETE]

function indexOf(action) {
    return values.indexOf(action)
}

function valueAt(index) {
    return index >= 0 && index < values.length
            ? values[index]
            : DEFAULT
}
