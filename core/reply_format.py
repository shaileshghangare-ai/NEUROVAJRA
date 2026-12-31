"""Conservative handling of short numbered example requests."""
import re

COUNTS = {"one":1, "two":2, "three":3, "four":4, "five":5,
          "एक":1, "दो":2, "तीन":3, "चार":4, "पाँच":5, "पांच":5}
COUNT = re.compile(r"(?<!\w)(" + "|".join(COUNTS) + r"|[1-5१-५])\s+(?:examples?\b|उदाहरण)", re.I)
ITEM = re.compile(r"(?<!\S)([1-9१-९])[.)]\s+")
END = re.compile(r"""[.!?।]["')”]*$""")


def requested(question):
    match = COUNT.search(question.lower())
    if not match:
        return 0
    value = match[1]
    return int(value) if value.isdigit() else COUNTS[value]


def parts(text):
    markers = list(ITEM.finditer(text))
    for index, marker in enumerate(markers):
        end = markers[index+1].start() if index+1 < len(markers) else len(text)
        yield int(marker[1]), text[marker.end():end].strip()


def join_reply(old, new):
    old, new = old.rstrip(), new.strip()
    if old.endswith(new):
        return old
    if new.startswith(old):
        return new
    for size in range(min(len(old), len(new), 512), 7, -1):
        if old[-size:].casefold() == new[:size].casefold():
            new = new[size:].lstrip()
            break
    if not new:
        return old
    return old + ("\n" if ITEM.match(new) else "" if new[0] in ".,!?।" else " ") + new


def format_reply(question, previous, chunk, clipped):
    count = requested(question)
    combined = join_reply(previous, chunk) if previous else chunk.strip()
    if not count:
        if previous and combined == previous.rstrip():
            return previous, True, "Repeated text ignored. Try a shorter question."
        return combined, clipped, ""
    # Only interpret explicit numbered lists. Never invent missing items.
    items = {}
    for n, body in parts(previous):
        if n != len(items) + 1 or n > count or not body:
            break
        items[n] = body
    incoming = list(parts(chunk))
    if not incoming and not items:
        return combined, clipped, "Unnumbered reply. Check the example count."
    if items and not END.search(items[len(items)]):
        prefix = chunk[:ITEM.search(chunk).start()] if incoming else chunk
        if prefix.strip() and not incoming:
            items[len(items)] = join_reply(items[len(items)], prefix)
        elif prefix.strip() and END.search(prefix.strip()):
            items[len(items)] = join_reply(items[len(items)], prefix)
    for number, body in incoming:
        if number > count or not body:
            continue
        if number == len(items) and not END.search(items[number]):
            items.pop(number)
        if number != len(items) + 1 or (items and not END.search(items[len(items)])):
            continue
        if any(body.casefold() == saved.casefold() for saved in items.values()):
            continue
        items[number] = body
    if not items:
        return previous or chunk, True, "Numbering incomplete. Ask for a new list starting at 1."
    text = "\n".join(f"{n}. {body}" for n, body in items.items())
    done = len(items) - int(not END.search(items[len(items)]))
    if previous and text == previous and done < count:
        return text, True, f"{done}/{count} complete lines. No progress. Ask separately for item {done+1}."
    if done < count:
        return text, True, f"{done}/{count} complete lines. Next requested item: {done+1}."
    return text, False, f"{count}/{count} numbered lines. Check the content."


def list_prompt(count, previous, hindi):
    entries = list(parts(previous))
    start = 1
    for n, body in entries:
        if n != start or not END.search(body):
            break
        start += 1
    if hindi:
        return f"{start}–{count}: छोटे वाक्य।"
    return f"Only items {start} to {count}. Numbered, 8 words each."


def repeated_advice(text):
    """Recognize a few recurring recommendations without merging distinct controls."""
    seen = set()
    for _, body in parts(text):
        line = body.splitlines()[0].casefold()
        if re.search(r"2fa|mfa|two.factor|दो चरण|पासवर्ड मैनेजर|password manager", line):
            continue
        if re.search(r"passwords?|पासवर्ड", line) and re.search(
                r"\b(?:strong|unique|different)\b|अलग|मजबूत|मज़बूत", line):
            if "strong-password" in seen:
                return True
            seen.add("strong-password")
    return False
