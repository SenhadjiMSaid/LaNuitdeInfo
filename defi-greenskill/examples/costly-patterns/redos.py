"""gs-py-redos-nested-quantifier: the same 'words separated by spaces' validator in Python."""
import json, os, re

BEFORE = re.compile(r"^(\w+\s?)*$")
AFTER = re.compile(r"^(?:\w+(?:\s\w+)*\s?)?$")  # same language, no ambiguity
rx = AFTER if os.environ.get("VARIANT") == "after" else BEFORE
samples = ["hello world", "a b c ", "", "x  y", "bad!", "trailing ", "tab\tsep", "aaaaaaaaaaaaaaaaaaaaaa!"]
adversarial = "a" * int(os.environ.get("N", 24)) + "!"
print(json.dumps([bool(rx.match(s)) for s in samples + [adversarial]]))
