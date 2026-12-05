# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors
"""Name the indexer that supplied an NZB: a clean name, and its ``<head>`` tag.

The download server reads ``<meta type="indexer">`` from an NZB's ``<head>``.
The tag is added to the bytes as they are sent, by editing the text before the
first ``<file>`` (where the NZB format puts ``<head>``): the document is never
parsed or rewritten, so a 100 MiB NZB costs one short scan. An NZB this module
cannot place the tag in safely is sent unchanged.
"""

import io
import re

# Row key: the indexer whose listing supplied a fleet row's NZB.
SUPPLIED_BY = "_supplied_by"
# The longest name sent, in UTF-8 bytes.
MAX_NAME_BYTES = 64
# How far into an NZB its first <file> is looked for; past this the NZB is
# sent unchanged.
_HEAD_WINDOW = 1024 * 1024
_READ_SIZE = 64 * 1024

# These patterns read bytes no parser has vetted yet (an indexer's reply), up
# to a megabyte of them, on a small box: each is written to give up or finish
# at once instead of rescanning. An attribute run stops at the next "<", and
# a comment, instruction, DOCTYPE or CDATA section that never closes is taken
# to run to the end of the bytes. So is a DOCTYPE with an internal subset
# ("[ ... ]"), whose end only a parser can find: no NZB an indexer writes has
# one, and such a document is sent unchanged.
_QUOTED = rb"""(?:[^<>"']|"[^"]*"|'[^']*')*"""
# Text that is not markup, blanked before the search so a tag written inside
# a comment or CDATA section is never taken for the real one.
_NOT_MARKUP = re.compile(
    rb"<!--.*?(?:-->|\Z)"
    rb"|<\?.*?(?:\?>|\Z)"
    rb"|<!\[CDATA\[.*?(?:\]\]>|\Z)"
    rb"|<!DOCTYPE(?:[^>\[\"']|\"[^\"]*(?:\"|\Z)|'[^']*(?:'|\Z))*(?:>|\[.*|\Z)",
    re.DOTALL,
)
_ELEMENT = re.compile(rb"<[A-Za-z_:]")
_FILE = re.compile(rb"<file(?=[\s>/])")
_HEAD = re.compile(rb"<head(?=[\s>/])")
# A start, end or self-closed tag: (slash of an end tag, name, attributes).
_TAG = re.compile(rb"<(/?)([A-Za-z_:][^\s<>/\"'=]*)(?=[\s>/])(" + _QUOTED + rb")>")
_ATTRIBUTE = re.compile(rb"""\s*([^\s=<>"'/]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_CHAR_REF = re.compile(rb"&#(?:[xX]([0-9a-fA-F]{1,6})|([0-9]{1,7}));")
# What a meta's text is besides its words: comments, instructions, and
# spaces written as character references. A CDATA section is matched whole
# (group 1 is its text, words like any other), so nothing written inside one
# is read as a comment; each alternative runs to the end of the text when it
# is not closed, so no byte is scanned twice.
_NOT_TEXT = re.compile(
    rb"<!--.*?(?:-->|\Z)|<\?.*?(?:\?>|\Z)|<!\[CDATA\[(.*?)(?:\]\]>|\Z)"
    rb"|&#(?:[xX]0*(?:20|9|[aA]|[dD])|0*(?:32|9|10|13));",
    re.DOTALL,
)


def clean_name(name):
    """An indexer's display name, safe in a copy label and in XML text.

    ``[`` and ``]`` (they delimit the copy label) and control characters are
    removed, whitespace runs become one space, and the result is cut to
    ``MAX_NAME_BYTES`` UTF-8 bytes on a character boundary. Empty when the
    indexer is not known.
    """
    if not isinstance(name, str):
        return ""
    text = " ".join("".join(_clean_char(char) for char in name).split())
    cut = text.encode("utf-8")[:MAX_NAME_BYTES]
    return cut.decode("utf-8", "ignore").rstrip()


def _clean_char(char):
    if char in "[]":
        return ""
    if char.isspace():
        return " "
    code = ord(char)
    if code < 0x20 or 0x7F <= code <= 0x9F:
        return ""  # control characters
    if 0xD800 <= code <= 0xDFFF or code in (0xFFFE, 0xFFFF):
        return ""  # cannot be written in UTF-8 or in XML
    return char


def supplier(row):
    """The clean name of the indexer whose NZB a fleet row carries.

    The listing that delivered the bytes when the fleet noted one (a mirror
    may have supplied a row's NZB), else the row's own indexer. Empty when
    neither is known.
    """
    if not isinstance(row, dict):
        return ""
    if SUPPLIED_BY in row:
        return clean_name(row[SUPPLIED_BY])
    return clean_name(row.get("indexer"))


def meta_tag(name):
    """``<meta type="indexer">`` for a clean ``name``, as ASCII bytes.

    ``&``, ``<`` and ``>`` are escaped, and a character outside ASCII is
    written as a character reference, so the tag reads the same whatever
    encoding the NZB declares.
    """
    text = name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return b'<meta type="indexer">%s</meta>' % text.encode("ascii", "xmlcharrefreplace")


def inject(nzb_bytes, name):
    """``nzb_bytes`` with the indexer tag in its ``<head>``; see ``_tagged``.

    Returned as-is when ``name`` is empty or the tag cannot be placed.
    """
    name = clean_name(name)
    if not name or not isinstance(nzb_bytes, (bytes, bytearray)):
        return nzb_bytes
    source = io.BytesIO(nzb_bytes)
    start, changed = _read_start(source, name)
    if not changed:
        return nzb_bytes
    return b"".join((start, memoryview(nzb_bytes)[source.tell() :]))


def read_start(source, name):
    """The start of the NZB open at ``source``, with the indexer tag added.

    Reads ``source`` (a seekable binary stream at its start) up to its first
    ``<file>`` and returns every byte read, the tag placed among them; the caller sends
    these and then the rest of the stream. Nothing is read (``b""``) when
    ``name`` is empty.
    """
    name = clean_name(name)
    return _read_start(source, name)[0] if name else b""


def _read_start(source, name):
    """``(bytes read from source, whether the tag was added to them)``."""
    data = b""
    size = _READ_SIZE
    while True:
        more = source.read(size)
        data += more
        size = len(data)  # each read doubles what is held: few passes over it
        cut, markup = _lead_end(data, not more)
        if cut is not None or not more or len(data) >= _HEAD_WINDOW:
            break
    lead = None if cut is None else _tagged(data[:cut], markup[:cut], name)
    if lead is None:
        return data, False
    lead, new_head = lead
    if new_head and (_HEAD.search(data, cut) or _head_ahead(source, data[-5:])):
        return data, False  # a <head> after the first <file>: not ours to judge
    return lead + data[cut:], True


def _head_ahead(source, tail):
    """Whether ``<head`` is written in the rest of ``source``.

    ``tail`` is the last few bytes already read, for a tag cut in two by the
    read. ``source`` is left where it was.
    """
    position = source.tell()
    try:
        for chunk in iter(lambda: source.read(_HEAD_WINDOW), b""):
            if _HEAD.search(tail + chunk):
                return True
            tail = chunk[-5:]
        return False
    finally:
        source.seek(position)


def _blank(data):
    """``data`` with comments, instructions, CDATA and the DOCTYPE spaced out."""
    return _NOT_MARKUP.sub(lambda match: b" " * len(match.group()), data)


def _lead_end(data, complete):
    """``(where the text before the first <file> ends, data blanked)``.

    ``(None, None)`` while no ``<file>`` has been read. An NZB with no
    ``<file>`` at all (``complete``) is all lead. The first ``<file>`` stands
    outside every blanked stretch, so the blanked lead is the blanked data up
    to it.
    """
    if not complete and b"<file" not in data:
        return None, None
    markup = _blank(data)
    found = _FILE.search(markup)
    if found:
        return found.start(), markup
    return (len(data), markup) if complete else (None, None)


def _children(markup, start):
    """The child elements of the element whose start tag ends at ``start``.

    ``(children, end tag of that element)``; each child is ``[start tag, end
    tag, whether it holds text only]``. A self-closed child is its own end
    tag. The element's end tag, and a child's, is None when ``markup`` stops
    before it.
    """
    children = []
    depth = 0
    for tag in _TAG.finditer(markup, start):
        if tag.group(1):
            if depth == 0:
                return children, tag
            depth -= 1
            if depth == 0:
                children[-1][1] = tag
            continue
        closed = tag.group(3).endswith(b"/")
        if depth == 0:
            children.append([tag, tag if closed else None, True])
        else:
            children[-1][2] = False
        if not closed:
            depth += 1
    return children, None


def _char(ref):
    """The byte a character reference stands for; itself when not ASCII."""
    code = int(ref.group(1), 16) if ref.group(1) else int(ref.group(2))
    return bytes((code,)) if code < 128 else ref.group(0)


def _is_indexer_type(attributes):
    """Whether a start tag's attributes hold ``type="indexer"``.

    The attributes are read one after another from the start, each with its
    quoted value, so ``type=`` written inside another attribute's value is
    not taken for the attribute. Reading stops at text that is not an
    attribute, which keeps it to one pass over hostile bytes.
    """
    attribute = _ATTRIBUTE.match(attributes)
    while attribute:
        if attribute.group(1) == b"type":
            value = attribute.group(2)
            if value is None:
                value = attribute.group(3)
            return _CHAR_REF.sub(_char, value).lower() == b"indexer"
        attribute = _ATTRIBUTE.match(attributes, attribute.end())
    return False


def _names_indexer(lead, meta):
    """Whether a child of ``<head>`` is an indexer meta with a name in it."""
    opened, closed, text_only = meta
    if opened.group(2) != b"meta" or not _is_indexer_type(opened.group(3)):
        return False
    if closed is opened:
        return False  # <meta type="indexer"/>
    if not text_only:
        return True  # elements inside it: not ours to judge, kept as it is
    text = lead[opened.end() : closed.start()]
    return bool(_NOT_TEXT.sub(lambda part: part.group(1) or b"", text).strip())


def _tagged(lead, markup, name):
    """``(lead with the indexer tag added, whether in a head of its own)``.

    ``lead`` is an NZB up to its first ``<file>`` and ``markup`` is ``lead``
    blanked. Only the root's own ``<head>`` and that
    head's own metas count; one nested deeper is another element's.

    - A ``<head>`` holding a non-empty ``<meta type="indexer">`` is kept: None.
    - Any other ``<head>`` gets the tag just before ``</head>``.
    - With no ``<head>``, one holding the tag follows the opening ``<nzb>``;
      the caller drops it when a ``<head>`` is written later in the NZB.

    None (send the NZB unchanged) when the text is not a plain NZB start: not
    ASCII-compatible (UTF-16), a DOCTYPE with an internal subset, a root other
    than ``<nzb>``, or a ``<head>`` that does not close before the first
    ``<file>``.
    """
    if lead[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in lead[:64]:
        return None
    first = _ELEMENT.search(markup)
    root = _TAG.match(markup, first.start()) if first else None
    if not root or root.group(2) != b"nzb" or root.group(3).endswith(b"/"):
        return None
    tag = meta_tag(name)
    heads = [
        child
        for child in _children(markup, root.end())[0]
        if child[0].group(2) == b"head"
    ]
    if not heads:
        new = lead[: root.end()] + b"<head>" + tag + b"</head>" + lead[root.end() :]
        return new, True
    head = heads[0][0]
    if heads[0][1] is head:  # <head/>
        opening = head.group()[:-2].rstrip() + b">"
        new = lead[: head.start()] + opening + tag + b"</head>" + lead[head.end() :]
        return new, False
    metas, end = _children(markup, head.end())
    if end is None or end.group(2) != b"head":
        return None
    if any(_names_indexer(lead, meta) for meta in metas):
        return None
    return lead[: end.start()] + tag + lead[end.start() :], False
