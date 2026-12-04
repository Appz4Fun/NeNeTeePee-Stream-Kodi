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
# to run to the end of the bytes.
_QUOTED = rb"""(?:[^<>"']|"[^"]*"|'[^']*')*"""
# Text that is not markup, blanked before the search so a tag written inside
# a comment or CDATA section is never taken for the real one.
_NOT_MARKUP = re.compile(
    rb"<!--.*?(?:-->|\Z)"
    rb"|<\?.*?(?:\?>|\Z)"
    rb"|<!\[CDATA\[.*?(?:\]\]>|\Z)"
    rb"|<!DOCTYPE[^>\[]*(?:\[[^\]]*(?:\]|\Z)[^>\[]*)*(?:>|\Z)",
    re.DOTALL,
)
_ELEMENT = re.compile(rb"<[A-Za-z_:]")
_NZB = re.compile(rb"<nzb(?=[\s>/])" + _QUOTED + rb">")
_FILE = re.compile(rb"<file(?=[\s>/])")
_HEAD = re.compile(rb"<head(?=[\s>/])" + _QUOTED + rb">")
_HEAD_END = re.compile(rb"</head\s*>")
# A meta's text holds no element; its CDATA is blanked in the text searched.
_META = re.compile(rb"<meta(?=[\s>/])(" + _QUOTED + rb"?)(?:/>|>([^<]*)</meta\s*>)")
# What a meta's text is besides its words.
_NOT_TEXT = re.compile(rb"<!--.*?-->|<!\[CDATA\[|\]\]>", re.DOTALL)
_INDEXER_TYPE = re.compile(rb"""(?:^|\s)type\s*=\s*(["'])\s*indexer\s*\1""", re.I)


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

    Reads ``source`` (a binary stream at its start) up to its first ``<file>``
    and returns every byte read, the tag placed among them; the caller sends
    these and then the rest of the stream. Nothing is read (``b""``) when
    ``name`` is empty.
    """
    name = clean_name(name)
    return _read_start(source, name)[0] if name else b""


def _read_start(source, name):
    """``(bytes read from source, whether the tag was added to them)``."""
    data = b""
    while True:
        more = source.read(_READ_SIZE)
        data += more
        cut = _lead_end(data, not more)
        if cut is not None or not more or len(data) >= _HEAD_WINDOW:
            break
    lead = None if cut is None else _tagged(data[:cut], name)
    if lead is None:
        return data, False
    return lead + data[cut:], True


def _blank(data):
    """``data`` with comments, instructions, CDATA and the DOCTYPE spaced out."""
    return _NOT_MARKUP.sub(lambda match: b" " * len(match.group()), data)


def _lead_end(data, complete):
    """Where the text before the first ``<file>`` ends, or None if not yet seen.

    An NZB with no ``<file>`` at all (``complete``) is all lead.
    """
    found = _FILE.search(_blank(data))
    if found:
        return found.start()
    return len(data) if complete else None


def _tagged(lead, name):
    """``lead`` (an NZB up to its first ``<file>``) with the indexer tag added.

    - A ``<head>`` holding a non-empty ``<meta type="indexer">`` is kept: None.
    - Any other ``<head>`` gets the tag just before ``</head>``.
    - With no ``<head>``, one holding the tag follows the opening ``<nzb>``.

    None (send the NZB unchanged) when the text is not a plain NZB start: not
    ASCII-compatible (UTF-16), a root other than ``<nzb>``, or an open
    ``<head>`` that does not close before the first ``<file>``.
    """
    if lead[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in lead[:64]:
        return None
    markup = _blank(lead)
    root = _NZB.search(markup)
    first = _ELEMENT.search(markup)
    if not root or first.start() != root.start() or root.group().endswith(b"/>"):
        return None
    tag = meta_tag(name)
    head = _HEAD.search(markup, root.end())
    if not head:
        return lead[: root.end()] + b"<head>" + tag + b"</head>" + lead[root.end() :]
    if head.group().endswith(b"/>"):
        opening = head.group()[:-2].rstrip() + b">"
        return lead[: head.start()] + opening + tag + b"</head>" + lead[head.end() :]
    end = _HEAD_END.search(markup, head.end())
    if not end:
        return None
    for meta in _META.finditer(markup, head.end(), end.start()):
        if not _INDEXER_TYPE.search(meta.group(1)) or meta.group(2) is None:
            continue
        # The text as written: a name inside CDATA is a name.
        if _NOT_TEXT.sub(b"", lead[meta.start(2) : meta.end(2)]).strip():
            return None
    return lead[: end.start()] + tag + lead[end.start() :]
