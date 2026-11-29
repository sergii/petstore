"""Small native GitHub reporting helpers; not a check runner or policy engine."""
import html
import os
from pathlib import Path

def escape_command(value, property_value=False):
    value = str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if property_value:
        value = value.replace(":", "%3A").replace(",", "%2C")
    return value

def annotation(level, message, file=None, line=None):
    if level not in ("error", "warning", "notice"):
        raise ValueError("Invalid annotation level")
    properties = []
    if file:
        path = Path(str(file))
        if not path.is_absolute() and ".." not in path.parts:
            properties.append("file=" + escape_command(path.as_posix(), True))
            if type(line) is int and line > 0:
                properties.append("line=" + str(line))
    print(f"::{level}{' ' + ','.join(properties) if properties else ''}::{escape_command(message)}")

def cell(value):
    return html.escape(str(value), quote=False).replace("|", "&#124;").replace("\r", " ").replace("\n", " ")

def summary(title, headers, rows, note=None):
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if not target:
        return
    with open(target, "a", encoding="utf-8") as stream:
        stream.write(f"## {cell(title)}\n\n")
        stream.write("| " + " | ".join(map(cell, headers)) + " |\n")
        stream.write("| " + " | ".join("---" for _ in headers) + " |\n")
        for row in rows:
            stream.write("| " + " | ".join(map(cell, row)) + " |\n")
        if note:
            stream.write("\n" + cell(note) + "\n")
        stream.write("\n")
