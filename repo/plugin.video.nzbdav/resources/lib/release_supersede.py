# SPDX-License-Identifier: GPL-3.0-or-later
"""Which listed releases their own REPACK or PROPER replaces.

A group that finds a fault in its release posts it again as a REPACK (or a
RERIP, which reads as one), or as a PROPER. Both stay listed: the first file
and its replacement are different releases to the same-release rule
(``release_match.same_release``), so neither is a copy of the other. The
picker strikes the replaced one through.

Three kinds of row, by the parsed ``repack`` / ``proper`` flags and the tag
``filter_tags.detect_revision`` is sure of:

* **replacement**: the name certainly carries the tag;
* **plain**: neither flag is set;
* **unsure**: a flag is set, but by a word that may belong to an episode
  title ("S03E02.A.Proper.Send.Off"), or by a tag written an unusual way.

A plain row is replaced when the list holds a replacement that is the same
release in everything else: title, year or episode, edition, resolution,
HDR, audio, channels, codec, source, HYBRID, group and the rest of
``release_match.release_profile``. An unsure row replaces nothing and is
never replaced. A group is needed on both, as everywhere the same-release
rule is used: another group's PROPER is a different encode, not this file
fixed. So a REPACK and a PROPER of one release do not replace each other,
and a REPACK2 beside a REPACK is left alone: no count is kept, so the two
read as one release already.
"""

import xbmc

from resources.lib.release_display import PROPER_LABEL, REPACK_LABEL

_REVISION_FLAGS = ("repack", "proper")
_LABELS = {"repack": REPACK_LABEL, "proper": PROPER_LABEL}


def revision_label(meta):
    """ "REPACK", "PROPER" or "": the picker's tag for a row's parsed flags.

    The flags the row's name is built from (``release_display``), so the tag
    and the name always agree. A name with both reads as a REPACK, the later
    of the two.
    """
    if not isinstance(meta, dict):
        return ""
    if meta.get("repack"):
        return REPACK_LABEL
    return PROPER_LABEL if meta.get("proper") else ""


def _certain_tag(row, meta):
    """The tag ``row`` certainly carries, as a label, or "".

    ``meta["revision"]`` when the parse stored it, else read from the name:
    metadata parsed before the tag was kept (a cached search), or built by
    hand, has no such key.
    """
    stored = meta.get("revision")
    if not isinstance(stored, str):
        from resources.lib.filter_tags import detect_revision
        from resources.lib.release_subject import release_name_from_subject

        stored = detect_revision(release_name_from_subject(row.get("title")))
    return _LABELS.get(stored, "")


def _untagged(row):
    """A copy of ``row`` with the REPACK and PROPER tags taken off.

    ``same_release`` on two such copies is the same-release rule with the
    two tags left out of the comparison, and nothing else changed.
    """
    from resources.lib import fallback_streams as _fs
    from resources.lib.release_match import _PROFILE_CACHE_KEY

    meta = dict(_fs._result_meta(row))
    for flag in _REVISION_FLAGS:
        meta[flag] = False
    copy = dict(row)
    copy.pop(_PROFILE_CACHE_KEY, None)
    copy["_meta"] = meta
    return copy


def _bucket_key(row):
    """What two rows of one release share, or None for a row that has none.

    The release profile with the two tags left out, and the episode set, as
    the picker's own grouping keys rows (``results_groups._grouping_key``);
    the title and year checks stay in ``same_release``. Read from the row's
    own cached profile, which the picker's grouping has filled already.
    """
    from resources.lib import fallback_streams as _fs
    from resources.lib.release_match import release_profile

    profile = tuple(
        (name, False if name in _REVISION_FLAGS else value)
        for name, value in release_profile(row)
    )
    if not dict(profile).get("group"):
        return None
    _title, _year, seasons, episodes, _part = _fs._release_identity(row)
    return (
        profile,
        tuple(episodes),
        tuple(seasons) if episodes else None,
        bool(row.get("_season_pack")),
    )


def _skipped(what, error):
    """Log a row or bucket left out because it could not be read.

    Leaving it out is the fail-closed answer: nothing is struck through on
    a guess. The reason goes to the debug log instead of being dropped.
    """
    xbmc.log(
        "NeNeTeePee-Stream-Kodi: REPACK check skipped {}: {}".format(what, error),
        xbmc.LOGDEBUG,
    )


def _candidates(rows):
    """``(row, tag)`` for the rows of ``rows`` that can take part: readable,
    not synthetic, and either a replacement (``tag`` is its label) or plain
    (``tag`` is ""). An unsure row is left out."""
    from resources.lib import fallback_streams as _fs

    out = []
    for row in rows:
        if not isinstance(row, dict) or row.get("_display_title"):
            continue
        try:
            meta = _fs._result_meta(row)
            tag = _certain_tag(row, meta)
            if tag or not revision_label(meta):
                out.append((row, tag))
        except Exception as error:  # pylint: disable=broad-except
            _skipped("an unreadable row", error)
    return out


def _replaced_in(plain, revised):
    """``{id(row): (tag, replacement)}`` for the rows of ``plain`` a row of
    ``revised`` replaces. ``revised`` is ``(row, tag)`` pairs of one bucket.

    When a REPACK and a PROPER both replace a row, the REPACK is named, as
    on a single name that carries both tags.
    """
    from resources.lib.release_match import same_release

    # One copy of each: its release profile is worked out once, not per pair.
    fixed = sorted(
        ((_untagged(row), tag, row) for row, tag in revised),
        key=lambda triple: triple[1] != REPACK_LABEL,
    )
    out = {}
    for row in plain:
        untagged = _untagged(row)
        for candidate, tag, original in fixed:
            if same_release(untagged, candidate):
                out[id(row)] = (tag, original)
                break
    return out


def superseded_rows(rows):
    """``{id(row): "REPACK" | "PROPER"}`` for each row of ``rows`` replaced
    by another row of ``rows``; the value is the replacement's tag.

    Fail-closed: a row that cannot be read is never struck through, and a
    synthetic row (the local season pack) takes no part. A list with no
    REPACK or PROPER in it, which is most of them, costs one look at each
    row's parsed tag.
    """
    return {key: tag for key, (tag, _row) in replacements(rows).items()}


def replacements(rows):
    """``{id(row): (tag, replacement)}`` for each row of ``rows`` replaced by
    another row of ``rows``: the replacement's tag and that row itself.

    The same answer as ``superseded_rows``, with the replacing row named so
    the ranking can put it first (``filter._lift_replacements``).
    """
    candidates = _candidates(rows)
    if not any(tag for _row, tag in candidates):
        return {}
    buckets = {}
    for row, tag in candidates:
        try:
            key = _bucket_key(row)
        except Exception as error:  # pylint: disable=broad-except
            _skipped("a row with no release key", error)
            key = None
        if key is None:
            continue
        plain, revised = buckets.setdefault(key, ([], []))
        if tag:
            revised.append((row, tag))
        else:
            plain.append(row)
    out = {}
    for plain, revised in buckets.values():
        if not plain or not revised:
            continue
        try:
            out.update(_replaced_in(plain, revised))
        except Exception as error:  # pylint: disable=broad-except
            _skipped("a release whose copies could not be compared", error)
    return out
