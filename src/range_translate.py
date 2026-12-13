"""Plan translations before modifying any Calc cells."""
from translate_client import translate

class TranslationCancelled(Exception):
    pass


def plan_range(selection, settings, source, target, translator=translate, progress=None):
    if not source or not target or target == "auto":
        raise ValueError("Select source and target languages")
    address = selection.getRangeAddress()
    width = address.EndColumn - address.StartColumn + 1
    height = address.EndRow - address.StartRow + 1
    if width * height > 10000:
        raise ValueError("Select at most 10000 cells")
    changes = []
    for row in range(height):
        for col in range(width):
            if progress is not None and progress(row * width + col, width * height) is False:
                raise TranslationCancelled("Translation cancelled")
            cell = selection.getCellByPosition(col, row)
            if cell.getType().value != "TEXT":
                continue
            original = cell.getString()
            if not original.strip():
                continue
            result = translator(settings["url"], original, source, target, settings.get("api_key", ""))
            if not isinstance(result, str):
                raise ValueError("Invalid translation response")
            if result != original:
                changes.append((col, row, original, result))
    if progress is not None and progress(width * height, width * height) is False:
        raise TranslationCancelled("Translation cancelled")
    return changes

def apply_in_place(selection, changes):
    # Check every source cell before writing anything.
    for col, row, original, result in changes:
        cell = selection.getCellByPosition(col, row)
        if cell.getType().value != "TEXT" or cell.getString() != original:
            raise ValueError("Source cells changed during translation")
    applied = []
    try:
        for col, row, original, result in changes:
            cell = selection.getCellByPosition(col, row)
            applied.append((cell, original))
            cell.setString(result)
    except Exception:
        for cell, original in reversed(applied):
            cell.setString(original)
        raise
    return len(applied)

def translate_selection(document, selection, settings, source, target, mode, translator=translate, progress=None):
    """Translate a contiguous range, optionally copying it first."""
    if mode not in ("replace", "right", "new_sheet"):
        raise ValueError("Unknown destination mode")
    address = selection.getRangeAddress()
    width = address.EndColumn - address.StartColumn + 1
    height = address.EndRow - address.StartRow + 1
    sheets = document.getSheets()
    sheet = sheets.getByIndex(address.Sheet)
    def check_merged_bounds(cell_range):
        bounds = cell_range.getRangeAddress()
        cursor = sheet.createCursorByRange(cell_range)
        cursor.collapseToMergedArea()
        expanded = cursor.getRangeAddress()
        if (expanded.StartColumn != bounds.StartColumn or expanded.EndColumn != bounds.EndColumn
                or expanded.StartRow != bounds.StartRow or expanded.EndRow != bounds.EndRow):
            raise ValueError("Selection intersects a merged cell; select the entire merged area")
    check_merged_bounds(selection)
    changes = plan_range(selection, settings, source, target, translator, progress)
    if mode == "right":
        col, row = address.EndColumn + 1, address.StartRow
        if col + width > sheet.getColumns().getCount():
            raise ValueError("Not enough columns for translation")
        destination = sheet.getCellRangeByPosition(col, row, col + width - 1, row + height - 1)
        check_merged_bounds(destination)
        for y in range(height):
            for x in range(width):
                if destination.getCellByPosition(x, y).getType().value != "EMPTY":
                    raise ValueError("Destination contains data")
    elif mode == "new_sheet":
        col, row = address.StartColumn, address.StartRow
        name = "Translation"
        index = 2
        while sheets.hasByName(name):
            name = "Translation " + str(index)
            index += 1
    undo = document.getUndoManager()
    # Unique context title prevents undoing an unrelated previous action on failure.
    import uuid
    title = "LibreTranslate " + uuid.uuid4().hex[:8]
    undo.enterUndoContext(title)
    try:
        if mode == "replace":
            count = apply_in_place(selection, changes)
        else:
            if mode == "new_sheet":
                sheets.insertNewByName(name, sheets.getCount())
                sheet = sheets.getByName(name)
                destination = sheet.getCellRangeByPosition(col, row, col + width - 1, row + height - 1)
            sheet.copyRange(sheet.getCellByPosition(col, row).getCellAddress(), address)
            count = apply_in_place(destination, changes)
    except Exception:
        undo.leaveUndoContext()
        if undo.isUndoPossible() and undo.getCurrentUndoActionTitle() == title:
            undo.undo()
        if mode == "new_sheet" and sheets.hasByName(name):
            sheets.removeByName(name)
        raise
    else:
        undo.leaveUndoContext()
        return count
