# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""Custom full-screen dialog for NZB search results selection."""

import re

import xbmc
import xbmcaddon
import xbmcgui

from resources.lib import (
    doc_fetch,
    nfo_viewer,
    picker_quit,
    release_docs,
    release_index,
)
from resources.lib.filter_audio import audio_label
from resources.lib.http_util import format_size as _format_size
from resources.lib.i18n import fmt as _fmt
from resources.lib.i18n import string as _string
from resources.lib.name_width import strike_percent
from resources.lib.picker_colors import RES_COLORS as _RES_COLORS
from resources.lib.picker_colors import SRC_COLORS as _SRC_COLORS
from resources.lib.release_display import (
    HYBRID_LABEL,
    UPSCALE_LABEL,
    clean_release_name,
    codec_label,
    display_name,
    dynamic_range,
)
from resources.lib.release_subject import name_form_key
from resources.lib.release_supersede import revision_label, superseded_rows
from resources.lib.results_groups import group_pick, release_groups
from resources.lib.results_input import OkHold

_SRC_SHORT = {
    "BluRay REMUX": "REMUX",
    "BluRay": "BluRay",
    "WEB-DL": "WEB-DL",
    "WEBRip": "WEBRip",
    "HDTV": "HDTV",
}


def _c(text, color):
    """Wrap text in Kodi [COLOR] tags."""
    if not text:
        return ""
    return "[COLOR {}]{}[/COLOR]".format(color, text)


# Row backgrounds for alternating stripes
_BG_A = "FF0C0C10"
_BG_B = "FF141417"
_AVAILABLE_LABEL = "DL"

ACTION_MOVE_LEFT = 1
ACTION_MOVE_RIGHT = 2
ACTION_SELECT = 7
ACTION_PREVIOUS_MENU = 10
ACTION_NAV_BACK = 92
ACTION_CONTEXT_MENU = 117

LIST_ID = 50
COMPACT_LIST_ID = 51
# Kodi shows the active view's list one frame after ``view`` is set, and a
# list that is not shown yet cannot take the focus (``_focus_list``).
_FOCUS_TRIES = 25
_FOCUS_WAIT_MS = 20

VIEW_LIST = "list"
VIEW_COMPACT = "compact"
# ``results_view`` setting values (settings.xml option order).
_VIEW_SETTING = {"0": VIEW_COMPACT, "1": VIEW_LIST}

# Indexer lines in the List compacted side panel before "+N more".
_PANEL_MAX_COPIES = 14
# Characters per line when the panel breaks a release name at its dots.
_PANEL_NAME_WIDTH = 46
_PANEL_RAW_COLOR = "FF6B7280"
# HYBRID has a slot and a color of its own, used by nothing else in the row.
_HYBRID_COLOR = "FF22D3EE"
# An upscale's warning takes that slot: it says why the row ranks last in
# its resolution, which matters more than HYBRID on the same row.
_UPSCALE_COLOR = "FFF87171"
# REPACK (and PROPER) is a tag like HYBRID, in the slot beside it and in a
# color of its own.
_REVISION_COLOR = "FFFB923C"
# The name of a release its own REPACK replaces: greyed, and struck through
# by the skin (the ``strike`` property).
_REPLACED_COLOR = "FF7C828D"
# The width of the name column in each view's rows (``results-dialog.xml``).
_LIST_NAME_WIDTH = 1140
_COMPACT_NAME_WIDTH = 860
_COPY_LEAD_COLOR = "FFFFFFFF"
_COPY_COLOR = "FF4A9EFF"
_COPIES_CHIP_COLOR = "FFA8CCFF"


def _available_text():
    return _c(_AVAILABLE_LABEL, "FF22C55E")


def _row_label(result):
    """A row's name: the internal label of a synthetic row, else the
    normalized release name (``release_display.display_name``)."""
    return result.get("_display_title") or display_name(result)


def _list_item(label):
    """A list row built off-screen.

    Every call on an on-screen ``ListItem`` (``setProperty`` above all) takes
    Kodi's graphics lock and waits for the frame being drawn. A row sets
    about two dozen properties, so a search with a few hundred releases
    spent tens of seconds on that lock before the list showed: 25 to 60
    seconds for 474 releases on a CoreELEC box, 0.2 seconds off-screen.
    The rows are not on screen until ``addItems`` puts them there.
    """
    return xbmcgui.ListItem(label=label, offscreen=True)


def _named_item(label, replaced_by, column_width):
    """An off-screen row named ``label``, struck through when a REPACK or
    PROPER of the same release is listed (``replaced_by`` is its tag).

    Kodi's text markup has no strikethrough, and a skin's font may not hold
    the combining stroke character, so the skin draws a line over the name.
    ``strike`` is how far along the ``column_width`` wide name column the
    line runs, in percent (``name_width.strike_percent``).
    """
    if not replaced_by:
        return _list_item(label)
    item = _list_item(_c(label, _REPLACED_COLOR))
    item.setProperty("strike", str(strike_percent(label, column_width)))
    return item


def _docs_tag(rows):
    """NFO and MEDIAINFO, for a release the viewer has one to show for.

    ``rows`` are a release's listings, lead first. A tag is there when the
    text is kept or, for an NFO, when a listing links to one
    (``doc_fetch.offered``): Left or Right opens the viewer on it.
    """
    title = rows[0].get("title") if rows else ""
    if not isinstance(title, str) or not title:
        return ""
    found = doc_fetch.offered(rows, name_form_key(title))
    return "  ".join(
        _c(release_docs.LABELS[kind], release_docs.COLORS[kind])
        for kind, has in zip(release_docs.KINDS, found)
        if has
    )


def _tags(rows):
    """A release's tags in one label: HYBRID or UPSCALE, REPACK or PROPER,
    NFO and MEDIAINFO, the ones that apply, two spaces apart.

    ``rows`` are the release's listings, lead first. The tags share a label
    under the name: a row has no room for a column per tag.
    """
    meta = rows[0].get("_meta") if rows and isinstance(rows[0], dict) else None
    meta = meta if isinstance(meta, dict) else {}
    tags = (
        _attribute_tag(meta),
        _c(revision_label(meta), _REVISION_COLOR),
        _docs_tag(rows),
    )
    return "  ".join(tag for tag in tags if tag)


def _build_result_item(result, row_index, replaced_by=""):
    """Build a styled ListItem for a single search result row."""
    li = _named_item(_row_label(result), replaced_by, _LIST_NAME_WIDTH)
    _set_result_properties(li, result)
    li.setProperty("tags", _tags([result]))
    # Alternating row background
    li.setProperty("row_bg", _BG_A if row_index % 2 == 0 else _BG_B)
    return li


def _attribute_tag(meta):
    """The row's colored attribute slot: UPSCALE, else HYBRID, else empty."""
    if meta.get("ai_upscale"):
        return _c(UPSCALE_LABEL, _UPSCALE_COLOR)
    return _c(HYBRID_LABEL, _HYBRID_COLOR) if meta.get("hybrid") else ""


def _set_result_properties(li, result):
    """Set a result row's colored metadata properties on ``li``."""
    meta = result.get("_meta", {})
    is_pack = bool(result.get("_season_pack"))

    res = meta.get("resolution", "")
    li.setProperty("resolution", _c(res, _RES_COLORS.get(res, "FFEEEEEE")))

    hdr_list = meta.get("hdr", [])
    if hdr_list:
        # "DV HDR10+" as in the row's name; "SDR" and unlisted values as is.
        # The Dolby Vision profile stays in the name: this column is narrow.
        hdr_text = dynamic_range(meta, profile=False) or " ".join(hdr_list)
        li.setProperty("hdr", _c(hdr_text, "FFFBBF24"))
    elif not is_pack:
        li.setProperty("hdr", _c(_string(30400), "FF6B7280"))
    else:
        li.setProperty("hdr", "")

    # "HEVC", "x265" or "H265" as the name spells it, as in the row's name.
    codec = codec_label(clean_release_name(result.get("title")), meta)
    li.setProperty("codec", _c(codec, "FF94A3B8"))

    audio_str = audio_label(
        meta.get("audio"), meta.get("channels"), meta.get("quality")
    )
    li.setProperty("audio", _c(audio_str, "FFE879A8"))

    quality = meta.get("quality", "")
    src_display = _SRC_SHORT.get(quality, quality)
    li.setProperty("quality", _c(src_display, _SRC_COLORS.get(quality, "FFAAAAAA")))
    li.setProperty("hybrid", _attribute_tag(meta))
    li.setProperty("repack", _c(revision_label(meta), _REVISION_COLOR))

    # Container (MKV, MP4, etc.)—default to MKV since most scene releases
    # are MKV and only MP4 releases tag the title.
    default_container = "" if is_pack else "MKV"
    container = (meta.get("container", "") or default_container).upper()
    # MKV green; everything else (incl. MP4, which is fully supported via the
    # stream proxy) gets neutral grey rather than error-red, so a supported
    # container is not flagged as a false negative.
    container_color = "FF34D399" if container == "MKV" else "FFA1A1AA"
    li.setProperty("container", _c(container, container_color))

    li.setProperty("size", _c(_format_size(result.get("size")), "FFA1A1AA"))
    li.setProperty("age", _c(result.get("age", ""), "FF6B7280"))
    li.setProperty("indexer", _c(result.get("indexer", ""), "FF4A9EFF"))
    group = meta.get("group", "") or result.get("_nogroup_label", "")
    li.setProperty("group", _c(group, "FF34D399" if meta.get("group") else "FFA1A1AA"))

    if result.get("_available"):
        li.setProperty("available", _available_text())

    reject = result.get("_filter_reject")
    li.setProperty(
        "filter_reason", _c(_fmt(30371, reject), "FFFBBF24") if reject else ""
    )


def _wrap_release_name(name, width=_PANEL_NAME_WIDTH):
    """Break a dotted release name into ``[CR]``-joined lines for the panel.

    Kodi wraps text only at spaces, so a scene name (no spaces) would be cut
    off; break it after a dot (or space) instead, keeping the dots visible.
    A single piece longer than ``width`` gets a line of its own.
    """
    lines = []
    line = ""
    piece = ""
    for char in str(name or ""):
        piece += char
        if char in ". ":
            if line and len(line) + len(piece) > width:
                lines.append(line)
                line = ""
            line += piece
            piece = ""
    if piece:
        if line and len(line) + len(piece) > width:
            lines.append(line)
            line = ""
        line += piece
    if line:
        lines.append(line)
    return "[CR]".join(lines)


_NAME_PIECE = re.compile(r"\[[^\[\]]*\]\s*|\S+\s*")


def _wrap_display_name(name, width=_PANEL_NAME_WIDTH):
    """Break a normalized name into ``[CR]``-joined lines for the panel.

    Lines break between words and between "[...]" blocks, never inside a
    block: Kodi alone would cut "[TrueHD Atmos 7.1]" at a space, and would
    not break the unspaced "][" run at all. A word longer than a line (a
    dotted name shown as listed) breaks at its dots.
    """
    lines = []
    line = ""
    for piece in _NAME_PIECE.findall(str(name or "")):
        if line and len(line) + len(piece.rstrip()) > width:
            lines.append(line.rstrip())
            line = ""
        if len(piece.rstrip()) > width:
            # A dotted name with no spaces (a row shown as listed): break
            # it at its dots, and let the next piece continue its last line.
            dotted = _wrap_release_name(piece, width).split("[CR]")
            lines.extend(dotted[:-1])
            piece = dotted[-1]
        line += piece
    if line.strip():
        lines.append(line.rstrip())
    return "[CR]".join(lines)


def _panel_raw_name(lead, label):
    """The lead copy's release name as its indexer listed it, in grey.

    Shown under the normalized name so a misparse is visible. Empty for a
    synthetic row and when the normalized name is the listed name already.
    """
    if lead.get("_display_title"):
        return ""
    raw = clean_release_name(lead.get("title"))
    if not raw or raw == label:
        return ""
    return _c(_wrap_release_name(raw), _PANEL_RAW_COLOR)


def _tech_summary(item_props):
    """The panel's one-line tech summary from a row's colored properties."""
    keys = (
        "resolution",
        "hdr",
        "codec",
        "audio",
        "quality",
        "hybrid",
        "repack",
        "container",
        "group",
    )
    return "   ".join(item_props[key] for key in keys if item_props.get(key))


def _panel_indexer_entries(group):
    """The group's copies gathered by indexer, in the order each first ranks."""
    entries = []
    by_name = {}
    for row in group:
        name = row.get("indexer", "") or ""
        entry = by_name.get(name)
        if entry is None:
            entry = by_name[name] = {"name": name, "copies": []}
            entries.append(entry)
        entry["copies"].append(row)
    return entries


# Characters of an indexer's name the panel's column holds on one line; a
# longer line would wrap and push every later row out of step.
_PANEL_INDEXER_WIDTH = 20


def _panel_indexer_name(name, copies):
    """ "NZB Finder x3", shortened so the line never wraps."""
    name = name or " "
    suffix = _fmt(30667, "", copies).strip() if copies > 1 else ""
    room = _PANEL_INDEXER_WIDTH - (len(suffix) + 1 if suffix else 0)
    if len(name) > room:
        name = name[: room - 1].rstrip() + "\u2026"
    return "{} {}".format(name, suffix) if suffix else name


def _size_bytes(row):
    try:
        return int(str(row.get("size") or "").strip())
    except (TypeError, ValueError):
        return 0


def _size_range(copies, lead):
    """One indexer's size cell: "39-42 GB" when its copies differ, else one size."""
    sizes = [size for size in (_size_bytes(row) for row in copies) if size > 0]
    single = _format_size(lead.get("size"))
    if len(sizes) < 2:
        return single
    # Whole gigabytes once every copy is about a gigabyte or more.
    unit, label = (1024**3, "GB") if min(sizes) >= 0.95 * 1024**3 else (1024**2, "MB")
    low, high = round(min(sizes) / unit), round(max(sizes) / unit)
    # Copies within the same whole number are one size to the eye.
    return single if low == high else "{}-{} {}".format(low, high, label)


_AGE_LABEL = re.compile(r"^\s*(\d+)\s*(day|month|year)s?\s*$")
_AGE_DAYS = {"day": 1, "month": 30, "year": 365}
_AGE_SHORT = {"day": "d", "month": "mo", "year": "y"}


def _age_parts(label):
    """``(days, short)`` for an age label ("3 days" -> ``(3, "3d")``), or None."""
    text = str(label or "").strip().lower()
    if text == "today":
        return 0, "0d"
    match = _AGE_LABEL.match(text)
    if match is None:
        return None
    count, unit = int(match.group(1)), match.group(2)
    return count * _AGE_DAYS[unit], "{}{}".format(count, _AGE_SHORT[unit])


def _age_range(copies, lead):
    """One indexer's age cell: "30d-2mo" when its copies differ, else one age."""
    single = lead.get("age", "") or ""
    parts = [part for part in (_age_parts(row.get("age")) for row in copies) if part]
    if len(parts) < 2:
        return single
    newest, oldest = min(parts), max(parts)
    return single if newest[1] == oldest[1] else "{}-{}".format(newest[1], oldest[1])


def _panel_copy_lines(group):
    """Panel columns (marks, indexers, sizes, ages): one line per indexer.

    An indexer that lists the release several times is one line, "NZB Finder
    x3", so every indexer carrying the release is visible instead of the first
    few copies and a "+N more". Its size and age are ranges when its copies
    differ ("39-42 GB", "30d-2mo"), so it is plain that more than one upload
    sits behind the line; otherwise they are those of the copy Enter plays
    when that indexer has it, else of its best-ranked copy. The indexer
    holding the copy Enter plays is highlighted.
    """
    pick = group_pick(group)
    entries = _panel_indexer_entries(group)
    shown = entries[:_PANEL_MAX_COPIES]
    if len(entries) > _PANEL_MAX_COPIES:
        shown = entries[: _PANEL_MAX_COPIES - 1]
        if not any(pick in entry["copies"] for entry in shown):
            holder = next(entry for entry in entries if pick in entry["copies"])
            shown = shown[:-1] + [holder]
    marks, indexers, sizes, ages = [], [], [], []
    for entry in shown:
        copies = entry["copies"]
        has_pick = any(row is pick for row in copies)
        lead = pick if has_pick else copies[0]
        available = any(row.get("_available") for row in copies)
        marks.append(_available_text() if available else " ")
        name = _panel_indexer_name(entry["name"], len(copies))
        indexers.append(_c(name, _COPY_LEAD_COLOR if has_pick else _COPY_COLOR))
        sizes.append(_c(_size_range(copies, lead) or " ", "FFA1A1AA"))
        ages.append(_c(_age_range(copies, lead) or " ", "FF6B7280"))
    if len(shown) < len(entries):
        marks.append(" ")
        indexers.append(_c(_fmt(30489, len(entries) - len(shown)), "FF9CA3AF"))
        sizes.append(" ")
        ages.append(" ")
    return ["[CR]".join(column) for column in (marks, indexers, sizes, ages)]


class _PropertyRecorder:  # pylint: disable=too-few-public-methods
    """Wrap a ListItem to remember the properties set on it."""

    def __init__(self, item):
        self.item = item
        self.props = {}

    def setProperty(self, key, value):  # pylint: disable=invalid-name
        self.props[key] = value
        self.item.setProperty(key, value)


def _build_group_item(group, row_index, replaced_by=""):
    """Build the List compacted row for one release group.

    The row is the group's lead (top-ranked) copy, built like a List row, plus
    the copy count, an any-copy DL mark, and the side-panel properties the skin
    reads from the focused item (``Container(51).ListItem.Property(...)``).
    The copy count is the separate uploads among the group's listings
    (``upload_count.count_copies``); the panel gives the listings too.
    ``replaced_by`` is the tag of a listed REPACK or PROPER of this release:
    the row is struck through and the panel says why.
    """
    lead = group[0]
    label = _row_label(lead)
    item = _named_item(label, replaced_by, _COMPACT_NAME_WIDTH)
    recorder = _PropertyRecorder(item)
    _set_result_properties(recorder, lead)
    item.setProperty("row_bg", _BG_A if row_index % 2 == 0 else _BG_B)
    item.setProperty("tags", _tags(group))
    count = len(group)
    indexers = []
    for row in group:
        name = row.get("indexer", "")
        if name and name not in indexers:
            indexers.append(name)
    any_available = any(row.get("_available") for row in group)
    if any_available:
        item.setProperty("available", _available_text())
    # Several indexers list one upload: the row counts separate uploads, and
    # the panel says how many listings and indexers they came from.
    uploads = release_index.copies_of(group) if count > 1 else 1
    if uploads > 1:
        item.setProperty("copies", _c(_fmt(30479, uploads), _COPIES_CHIP_COLOR))
        if uploads == count:
            kicker = _fmt(30478, count, len(indexers))
        else:
            kicker = _fmt(30700, uploads, count, len(indexers))
    elif count > 1:
        item.setProperty("copies", _c(_string(30702), _COPIES_CHIP_COLOR))
        kicker = _fmt(30701, count, len(indexers))
    else:
        item.setProperty("copies", _c(lead.get("indexer", ""), "FF4A9EFF"))
        kicker = _fmt(30480, lead.get("indexer", "") or "?")
    item.setProperty("panel_kicker", kicker)
    item.setProperty("panel_title", _wrap_display_name(label))
    item.setProperty("panel_raw", _panel_raw_name(lead, label))
    item.setProperty("panel_tech", _tech_summary(recorder.props))
    marks, names, sizes, ages = _panel_copy_lines(group)
    item.setProperty("panel_marks", marks)
    item.setProperty("panel_indexers", names)
    item.setProperty("panel_sizes", sizes)
    item.setProperty("panel_ages", ages)
    foot = _string(30487 if any_available else 30488)
    if replaced_by:
        foot = "{}[CR]{}".format(_c(_fmt(30770, replaced_by), _REVISION_COLOR), foot)
    item.setProperty("panel_foot", foot)
    # The highlighted (white) panel line is the copy Enter plays.
    return item


def _provider_only(results):
    """``results`` with the synthetic local season-pack row excluded.

    ``_prepend_pack`` inserts that row into both the filtered and
    all-rows views, so it is always non-empty/truthy even when zero
    online provider results survived filtering. Callers deciding
    "did anything real pass the filters" must check this, not the raw
    list.
    """
    return [
        row
        for row in results
        if not (isinstance(row, dict) and row.get("_season_pack"))
    ]


class ResultsDialog(xbmcgui.WindowXMLDialog):
    """Full-screen NZB results selection dialog with a show-all toggle."""

    def __init__(self, *args, **kwargs):
        self.results = kwargs.get("results", [])
        self.all_results = kwargs.get("all_results") or []
        self.title = kwargs.get("title", "")
        self.year = kwargs.get("year", "")
        self.total_count = kwargs.get("total_count", 0)
        self.view = VIEW_COMPACT if kwargs.get("view") == VIEW_COMPACT else VIEW_LIST
        self._list_id = COMPACT_LIST_ID if self.view == VIEW_COMPACT else LIST_ID
        self._entries = []
        self.show_all = not _provider_only(self.results) and bool(self.all_results)
        self.selected_result = None
        self._closing = False
        self._viewing = False
        # Deletes this search's cache entry; None when it has none to drop.
        self._drop_cache = kwargs.get("drop_cache")
        self._asking = False
        self._ok_hold = OkHold(self._show_all, self._select_focused)
        super().__init__(*args)

    def _toggle_available(self):
        """Keep a zero-survivors picker pinned to its non-empty show-all view."""
        return bool(self.results) and bool(self.all_results)

    def _active_results(self):
        return self.all_results if self.show_all else self.results

    def _build_entries(self, active):
        """One entry (a list of rows, lead first) per list row of this view."""
        if self.view == VIEW_COMPACT:
            return release_groups(active)
        return [[row] for row in active]

    def _footer_hints(self):
        if not self._toggle_available():
            return _string(30370)
        if self.show_all:
            return _string(30369)
        return _fmt(30368, len(self.all_results) - len(self.results))

    def _populate(self):
        """(Re)build the list control and window properties for the active view."""
        active = self._active_results()
        title_display = self.title
        if self.year:
            title_display = "{} ({})".format(self.title, self.year)
        self._entries = self._build_entries(active)
        compact = self.view == VIEW_COMPACT
        releases = len(self._entries)
        self.setProperty("view", self.view)
        self.setProperty("title", title_display)
        if compact:
            self.setProperty("count", _fmt(30481, releases, len(active)))
            sort_info = "{} · {}".format(_string(30111), _string(30492))
            self.setProperty("sort_info", sort_info)
        else:
            self.setProperty("count", _fmt(30110, len(active)))
            self.setProperty("sort_info", _string(30111))
        if self.show_all and compact:
            self.setProperty("filter_info", _fmt(30483, len(active), releases))
        elif self.show_all:
            self.setProperty("filter_info", _fmt(30367, len(active)))
        elif compact:
            self.setProperty(
                "filter_info", _fmt(30482, releases, len(active), self.total_count)
            )
        else:
            self.setProperty("filter_info", _fmt(30112, len(active), self.total_count))
        hints = "{}     {}".format(_string(30773), self._footer_hints())
        if self.all_results and self._ok_hold.available:
            hints += "     " + _string(30477)
        self.setProperty("footer_hints", hints)

        list_control = self.getControl(self._list_id)
        list_control.reset()
        # Rows a REPACK or PROPER in this same view replaces. A group's rows
        # share one release profile, so its lead answers for the group.
        replaced = superseded_rows(active)
        build = _build_group_item if compact else _build_result_item
        items = [
            build(entry if compact else entry[0], i, replaced.get(id(entry[0]), ""))
            for i, entry in enumerate(self._entries)
        ]
        list_control.addItems(items)

    def _focused_entry(self):
        """The focused entry (list of rows) of the active view, or None."""
        pos = self.getControl(self._list_id).getSelectedPosition()
        if isinstance(pos, int) and 0 <= pos < len(self._entries):
            return self._entries[pos]
        return None

    def _focused_id(self):
        """The focused control's id, or None when nothing has the focus."""
        try:
            return self.getFocusId()
        except RuntimeError:
            return None

    def _focus_list(self):
        """Give the active view's list the focus, once Kodi shows it.

        Which list is shown follows the ``view`` property, and Kodi only
        acts on that with its next frame. A short list is built before that
        frame is drawn; the list is then still hidden, refuses the focus,
        and every key would go nowhere. So the focus is asked for until the
        list has it, for half a second at most.
        """
        for _ in range(_FOCUS_TRIES):
            self.setFocusId(self._list_id)
            if self._closing or self._focused_id() == self._list_id:
                return
            xbmc.sleep(_FOCUS_WAIT_MS)

    def onInit(self):
        """Populate the dialog with results data."""
        if self.all_results:
            self._ok_hold.start()
        self._populate()
        self._focus_list()

    def _toggle_show_all(self):
        """Flip views, repopulate, and re-focus the same row by identity.

        In List compacted the groups are rebuilt for the new row set, so the
        focus lands on whichever new group holds the previously focused lead.
        """
        entry = self._focused_entry()
        focused = entry[0] if entry else None
        self.show_all = not self.show_all
        self._populate()
        index = 0
        if focused is not None:
            for i, rows in enumerate(self._entries):
                if any(row is focused for row in rows):
                    index = i
                    break
        self.getControl(self._list_id).selectItem(index)
        self.setFocusId(self._list_id)

    def _select_focused(self):
        """Record the focused row and close.

        For a List compacted group that is ``group_pick``: an already
        downloaded copy when the group has one, else the lead copy.
        """
        if self._closing:
            return
        entry = self._focused_entry()
        self.selected_result = group_pick(entry) if entry else None
        self.close()

    def _open_viewer(self):
        """Show the focused release's NFO and MediaInfo (``nfo_viewer``).

        The viewer may read texts that were not kept before, so the row's
        NFO and MEDIAINFO tags are set afresh when it closes.
        """
        entry = self._focused_entry()
        if self._closing or self._viewing or not entry:
            return
        self._viewing = True
        try:
            nfo_viewer.show(entry, self._active_results())
            item = self.getControl(self._list_id).getSelectedItem()
            if item is None or self._focused_entry() is not entry:
                return
            item.setProperty("tags", _tags(entry))
        finally:
            self._viewing = False

    def _show_all(self):
        """A held OK always turns off filters, including when they are already off."""
        if not self._closing and self.all_results and not self.show_all:
            self._toggle_show_all()

    def close(self):
        """Stop hold detection before the picker goes away."""
        self._closing = True
        self._ok_hold.close()
        super().close()

    def _cancel(self):
        self.selected_result = None
        self.close()

    def _back(self):
        """Back or Escape: ask whether to quit, and whether to drop the cache.

        The menu (``picker_quit``) is only asked when this search has a cache
        entry to drop; a picker without one closes at once, as before. Its
        "Cancel" row, and Back on the menu, return to the list.
        """
        if self._closing or self._asking:
            return
        if self._drop_cache is None:
            self._cancel()
            return
        self._asking = True
        try:
            choice = picker_quit.ask()
        finally:
            self._asking = False
        if choice == picker_quit.CHOICE_STAY:
            return
        if choice == picker_quit.CHOICE_QUIT_DROP:
            picker_quit.drop(self._drop_cache)
        self._cancel()

    def onClick(self, controlId):
        """Handle item selection."""
        if controlId == self._list_id and not self._ok_hold.defer_selection():
            self._select_focused()

    def onAction(self, action):
        """Handle keyboard/remote actions."""
        action_id = action.getId()
        if action_id in (ACTION_SELECT,):
            if (
                self._focused_id() == self._list_id
                and not self._ok_hold.defer_selection()
            ):
                self._select_focused()
        elif action_id in (ACTION_MOVE_LEFT, ACTION_MOVE_RIGHT):
            if self._focused_id() == self._list_id:
                self._open_viewer()
        elif action_id in (ACTION_PREVIOUS_MENU, ACTION_NAV_BACK):
            self._back()
        elif action_id in (ACTION_CONTEXT_MENU, 0xF043):
            # Kodi emits ContextMenu early for a native long OK press. Wait
            # for the physical release or five seconds on supported devices.
            if self._ok_hold.defer_selection():
                return
            if self._toggle_available():
                self._toggle_show_all()

    def get_selected_result(self):
        """Return the chosen result dict, or ``None`` when cancelled."""
        return self.selected_result


def _results_view(addon):
    """The ``results_view`` setting as a view name; List compacted by default.

    Read on the picker's own (Kodi add-on) thread, like the rest of
    ``show_results_dialog``. An unset or unknown value is the default.
    """
    try:
        value = str(addon.getSetting("results_view") or "").strip()
    except Exception:  # pylint: disable=broad-except
        value = ""
    return _VIEW_SETTING.get(value, VIEW_COMPACT)


def show_results_dialog(  # pylint: disable=too-many-arguments
    results, title="", year="", total_count=0, all_results=None, drop_cache=None
):
    """Show the full-screen results dialog and wait for the user pick.

    Args:
        results: List of filtered result dicts (must include
            ``title``, ``size``, ``_meta`` per ``filter_results``).
        title: Movie or show title for the dialog heading.
        year: Release year (movies) or show year (episodes),
            displayed beside the title.
        total_count: Number of results before filtering, used to
            render "Showing N of M" in the dialog header.
        all_results: Optional unfiltered row list (same dict objects as
            ``results`` plus the filter-rejected ones). When provided with
            a non-empty filtered list, the context-menu button toggles
            the filter status even when both lists contain the same rows;
            when ``results`` is empty the dialog opens directly in show-all mode.
        drop_cache: Optional callable that deletes this search's cache
            entry (``cache.current_dropper``). With one, Back opens a menu:
            quit, quit and drop the cache, or stay. Without one, Back
            closes the picker at once.

    Returns:
        The chosen result dict (same object reference from whichever view
        was active) when the user picks one, or ``None`` when the user
        cancels the dialog or no results are available. In List compacted
        (the ``results_view`` default) a picked group returns its first
        already-downloaded copy, else its lead, top-ranked copy; the other
        copies stay in ``results`` for the same-release backups.
    """
    addon = xbmcaddon.Addon("plugin.video.nzbdav")
    addon_path = addon.getAddonInfo("path")
    view = _results_view(addon)

    dialog = ResultsDialog(
        "results-dialog.xml",
        addon_path,
        "Default",
        "1080i",
        results=results,
        title=title,
        year=year,
        total_count=total_count,
        all_results=all_results,
        view=view,
        drop_cache=drop_cache,
    )
    try:
        dialog.doModal()
        selected = dialog.get_selected_result()
    finally:
        dialog.close()
    del dialog
    return selected


def _format_date(pubdate):
    """Extract YYYY-MM-DD from an RFC 2822 pubdate string."""
    if not pubdate:
        return ""
    try:
        from email.utils import parsedate_to_datetime

        dt = parsedate_to_datetime(pubdate)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return pubdate[:10] if len(pubdate) >= 10 else pubdate


def _lang_short(lang):
    """Convert language name to short code."""
    _MAP = {
        "English": "EN",
        "Spanish": "ES",
        "French": "FR",
        "German": "DE",
        "Italian": "IT",
        "Portuguese": "PT",
        "Dutch": "NL",
        "Russian": "RU",
        "Japanese": "JA",
        "Korean": "KO",
        "Chinese": "ZH",
        "Arabic": "AR",
        "Hindi": "HI",
    }
    return _MAP.get(lang, lang[:2].upper() if lang else "")
