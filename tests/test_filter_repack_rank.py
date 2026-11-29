# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""Relevance: a REPACK or PROPER ranks above the release it replaces."""

from resources.lib.filter import _sort_results, parse_title_metadata

FIRST = "Metropolis.1927.2160p.UHD.BluRay.REMUX.HDR.HEVC.TrueHD.7.1.Atmos-CiNEPHiLES"
REPACK = (
    "Metropolis.1927.REPACK.2160p.UHD.BluRay.REMUX.HDR.HEVC.TrueHD.7.1.Atmos-CiNEPHiLES"
)
PLAIN = "Metropolis.1927.1080p.BluRay.x264.DTS-GRPA"
PLAIN_REPACK = "Metropolis.1927.REPACK.1080p.BluRay.x264.DTS-GRPA"
PLAIN_PROPER = "Metropolis.1927.PROPER.1080p.BluRay.x264.DTS-GRPA"
OTHER = "Metropolis.1927.1080p.BluRay.x264.DTS-GRPB"
SIZE = "50000000000"


def _row(title, link, size=SIZE):
    return {
        "title": title,
        "link": link,
        "size": size,
        "pubdate": "",
        "_meta": parse_title_metadata(title),
    }


def _order(rows):
    return [row["link"] for row in _sort_results(rows, {"sort_order": 0})]


def test_repack_with_fewer_copies_ranks_above_the_release_it_replaces():
    # Ten copies of the first post, five of its REPACK: the REPACK leads.
    rows = [_row(FIRST, "f%d" % n) for n in range(10)]
    rows += [_row(REPACK, "r%d" % n) for n in range(5)]

    order = _order(rows)

    assert order[:5] == ["r0", "r1", "r2", "r3", "r4"]
    assert order[5:] == ["f%d" % n for n in range(10)]


def test_a_single_copy_repack_still_ranks_above_its_release():
    rows = [_row(PLAIN, "p%d" % n) for n in range(4)]
    rows.append(_row(OTHER, "o1"))
    rows.append(_row(OTHER, "o2"))
    rows.append(_row(PLAIN_REPACK, "r1"))

    order = _order(rows)

    assert order.index("r1") < order.index("p0")
    # The other group keeps its place relative to the first post.
    assert order.index("p3") < order.index("o1")


def test_proper_ranks_above_the_release_it_replaces():
    rows = [_row(PLAIN, "p1"), _row(PLAIN, "p2"), _row(PLAIN_PROPER, "q1")]

    assert _order(rows)[0] == "q1"


def test_a_repack_from_another_group_is_not_lifted():
    rows = [
        _row(OTHER, "o1"),
        _row(OTHER, "o2"),
        _row(OTHER, "o3"),
        _row(PLAIN_REPACK, "r1"),
        _row(PLAIN_REPACK, "r2"),
    ]

    assert _order(rows) == ["o1", "o2", "o3", "r1", "r2"]


def test_a_better_release_stays_above_a_repack():
    rows = [
        _row(FIRST, "f1"),
        _row(FIRST, "f2"),
        _row(PLAIN, "p1"),
        _row(PLAIN, "p2"),
        _row(PLAIN_REPACK, "r1"),
    ]

    assert _order(rows) == ["f1", "f2", "r1", "p1", "p2"]


def test_a_repack_already_first_keeps_the_order():
    rows = [_row(REPACK, "r1"), _row(REPACK, "r2"), _row(FIRST, "f1")]

    assert _order(rows) == ["r1", "r2", "f1"]


def test_lists_without_a_repack_are_untouched():
    rows = [_row(PLAIN, "p1"), _row(OTHER, "o1"), _row(OTHER, "o2")]

    assert _order(rows) == ["o1", "o2", "p1"]
