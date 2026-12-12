"""Plan translations before modifying any Calc cells."""
from translate_client import translate

def plan_range(selection, settings, source, target, translator=translate):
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
