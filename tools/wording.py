"""One word for one thing in all the books: they were put into English by several hands, some of them American."""
import json
import re
from pathlib import Path

WORDS = json.loads(Path(__file__).with_name("british.json").read_text())  # longer ones before those they contain


def british(text):
    for word, better in WORDS.items():
        flags = 0 if word.isupper() else re.I
        text = re.sub(rf"(?<![\w/]){re.escape(word)}((?:e?s)?)(?!\w)", lambda found: put(better, found, word), text, flags=flags)
    return text


def put(better, found, word):
    """The better word, in the plural and with a capital if the other one was."""
    if found[1]:
        better += "es" if re.search(r"(?:s|sh|ch|x)$", better) else "s"
    return capital(better) if found[0][0].isupper() and word[0].islower() else better


def capital(text):
    return text[:1].upper() + text[1:]
