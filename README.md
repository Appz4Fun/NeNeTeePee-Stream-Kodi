# NeNeTeePee-Stream-Kodi add-on

Beta 2.0.0-beta.3 and later use the Kodi menu name **NeNeTeePee-Stream-Kodi**. Stable 1.2.3 still uses **NZB-DAV**. In Stable, choose that name wherever these instructions show **NeNeTeePee-Stream-Kodi**.

[![CI](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/ci.yml/badge.svg)](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/ci.yml)
[![CodeQL](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/codeql.yml/badge.svg)](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/codeql.yml)
[![Release](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/release.yml/badge.svg)](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/release.yml)
[![Docs](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/pages.yml/badge.svg)](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/actions/workflows/pages.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Kodi](https://img.shields.io/badge/Kodi-21%20Omega-blue.svg)](https://kodi.tv/)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)

A Kodi 21 (Omega) player/resolver add-on that streams Usenet media through
[TMDBHelper](https://github.com/jurialmunkey/plugin.video.themoviedb.helper). You
browse a movie or TV episode in TMDBHelper, NeNeTeePee-Stream-Kodi searches your indexers, you
pick a release, and NeNeTeePee-Stream-Kodi streams it through
[nzbdav](https://github.com/nzbdav-dev/nzbdav) or
[InfiniDysk](https://github.com/infinidysk/infinidysk), with a progress bar,
seeking, and automatic recovery when a source goes bad. No manual NZB handling
required. Optional download-first backends for
[RustyGet](https://github.com/Appz4Fun/RustyGet) and NZBGet are also available.

> **This add-on provides software, not content.** You bring your own indexers
> (NZBHydra2, Prowlarr, or direct Newznab), your own nzbdav, InfiniDysk,
> RustyGet or NZBGet server, and your own Usenet provider.

In Beta 2.0.0-beta.3 and later, StreamNZB is also available in the **Playback backend** dropdown. Enter its
reachable server URL and stream token, and use the existing TMDBHelper player.
StreamNZB supplies the release list and playback URL, with no NeNeTeePee-Stream-Kodi indexer,
WebDAV, or proxy configuration required. See the
[StreamNZB setup and recovery limits](docs-site/features/streamnzb-backend.md).

NZBHydra2 backup discovery reuses the initial search response after you pick an
NZB. It does not run another indexer search; uploads hidden by Hydra are not
available as backups unless Hydra returned them in that response.

## 📖 Full documentation

**This README is the short version. The complete guide, with every setting, every
feature, and a technical breakdown of how it all works, lives at:**

### Documentation

[Read the documentation](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/).

There you'll find [getting-started walkthroughs](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/prerequisites/),
a [complete settings reference](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/reference/settings/),
[feature guides](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/),
and a [technical "how it works" section](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/how-it-works/architecture/)
with architecture diagrams.

## How it works

```mermaid
flowchart LR
    A[TMDBHelper] -->|movie / episode| B[NeNeTeePee-Stream-Kodi add-on]
    B -->|Newznab / native search| C[NZBHydra2 / Prowlarr /<br/>direct indexers]
    C -->|results| B
    B -->|you pick a result| D{Filter & rank}
    D -->|submit NZB| E[nzbdav]
    E -->|poll status| B
    E -->|WebDAV| F[Local stream proxy]
    F -->|range requests, gap recovery| G[Kodi player]
```

nzbdav (or InfiniDysk) handles both fetching and serving over WebDAV, so you
don't need a separate download client. A background stream proxy adds seeking,
on-the-fly remuxing, and mid-playback source switching. With the optional
RustyGet or NZBGet backend, the server downloads the whole file first and Kodi
plays it from an SMB share or a local/mounted folder.

## Requirements

| Component | Description |
|-----------|-------------|
| **Kodi 21 (Omega)** | Or later |
| **InfiniDysk** *(recommended)* or **nzbdav** | Running and reachable (submission API + WebDAV). InfiniDysk is the maintained nzbdav fork and uses the same settings |
| **RustyGet** or **NZBGet** *(optional, instead of nzbdav)* | JSON-RPC API plus a completed folder Kodi can read |
| **NZBHydra2**, **Prowlarr**, *or* **direct Newznab indexers** | At least one search provider |
| **TMDBHelper** | To browse titles and trigger playback |
| **ffmpeg** *(recommended)* | Enables the optional remux tiers; without it the proxy uses pass-through |

See [Prerequisites](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/prerequisites/)
for details.

## Installation

### From the Appz4Fun Kodi repository (recommended)

NeNeTeePee-Stream-Kodi is distributed through the
[Appz4Fun Kodi repository](https://github.com/Appz4Fun/Appz4Fun-Kodi-Repo), which
delivers automatic updates on one of two channels:

| Channel | Repository add-on | NeNeTeePee-Stream-Kodi today |
|---------|-------------------|---------------|
| **Stable** | `repository.appz4fun.stable` | 1.2.3 |
| **Beta** | `repository.appz4fun.beta` | 2.0.0-rc.1 (pre-releases included) |

1. Open [appz4fun.github.io/Appz4Fun-Kodi-Repo](https://appz4fun.github.io/Appz4Fun-Kodi-Repo/)
   and download the channel zip (for example `repository.appz4fun.stable-1.0.1.zip`).
2. In Kodi, go to **Settings → System → Add-ons** → enable **Unknown sources**.
3. **Settings → Add-ons → Install from zip file** → select the channel zip.
4. **Settings → Add-ons → Install from repository → Appz4Fun Repository** (or
   **Appz4Fun Repository (Beta)**) → **Video add-ons** → install **NeNeTeePee-Stream-Kodi**.
   Future updates on that channel install automatically.

Kodi only updates a third-party add-on from the repository it was installed
from, so to switch channels (or move an existing install onto the new
repository), install the other repository zip, then open NeNeTeePee-Stream-Kodi's add-on info
page → **Versions** and pick the version listed under that repository. See
[Beta channel and beta features](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/beta-channel/)
for what the beta adds and how to switch.

> **Upgrading from the old repository?** NeNeTeePee-Stream-Kodi used to be distributed from the
> **NZB-DAV Repository** (legacy) add-on (`repository.nzbdav`) at
> `https://appz4fun.github.io/nzbdavkodi/`. That address no longer supplies add-on metadata, so installs made from it no longer update. Install an Appz4Fun repository zip using the earlier steps, reinstall NeNeTeePee-Stream-Kodi from it
> through **Versions** (settings are kept), then remove the old `nzbdav`
> file-manager source and the old **NZB-DAV Repository** (legacy) add-on.

### Manual install

Download `plugin.video.nzbdav-<version>.zip` from the
[releases page](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases) (releases
marked **Pre-release** are beta builds), then **Settings → Add-ons → Install
from zip file**. Manual installs don't auto-update.

Full steps: [Install the add-on](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/installation/).

## Quick setup

1. Open **My add-ons → Video add-ons → NeNeTeePee-Stream-Kodi → Configure** and enter your
   **nzbdav** URL + API key and **WebDAV** credentials (InfiniDysk uses the same
   fields). Use the **Test** actions. To use RustyGet or NZBGet instead, fill in the
   **Playback backend** tab after selecting **RustyGet** or **NZBGet** in the
   dropdown.
2. Enable a search provider and test it. [NZBHydra2](https://github.com/theotherp/nzbhydra2)
   is recommended over entering each indexer's API on the Indexers tab: it's
   easier to manage and highly configurable, and results still show which
   indexer they came from.
3. On the **Player Installation** tab, select **Install TMDBHelper Player**.
4. Restart Kodi (or run TMDBHelper **Players → Update players**), then set
   **Default player (Movies)** and **Default player (TV Shows)** to **NeNeTeePee-Stream-Kodi**.
5. Play a title from TMDBHelper.

Full walkthrough:
[Configure connections](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/configuration/) ·
[Set up TMDBHelper](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/tmdbhelper/) ·
[Play your first title](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/getting-started/first-playback/).

## Key features

- **Multi-provider search** across NZBHydra2, Prowlarr, and direct Newznab
  indexers, merged and de-duplicated. Optional TVDB-aware TV search resolves a
  show's id for more accurate episode results.
- **Quality filtering and ranking** by resolution, HDR, audio, codec, language,
  release group, size, and keywords. Default-enabled Other / Unknown options
  prevent unrecognized formats from disappearing. Relevance ranks resolution
  first, then CiNEPHiLES and FraMeSToR, releases with a group, HDR, Hybrid
  REMUX / REMUX, three audio tiers (lossless first) and three editable TRaSH
  remux group tiers, and among ties prefers the release with more NZB copies.
- **A compact release picker**: each release appears once, however many
  indexers carry it, with a side panel listing its copies. One same-release
  rule drives the picker, the copies tiebreak and NZBGet duplicate backups.
  **Sorting › Results view › List** restores one row per copy. Every row is
  shown under one normalized name, such as
  `Movie (2024) [Remux-2160p][HYBRID][DV HDR10+][TrueHD Atmos 7.1][HEVC]-GROUP`,
  whatever the indexer sent. HYBRID and REPACK releases get their own colored
  tags, and a release its own REPACK replaces is struck through.
- **An NFO and MediaInfo viewer in the picker**: Left or Right on a release
  shows its NFO and MediaInfo over the list, in a terminal font, one tab per
  unique text with every indexer that carries it. Under the text, what it
  says of the release is marked as confirming the name or as new. Rows carry
  `NFO` and `MEDIAINFO` tags for what there is to open.
- **Exact season-pack playback and reuse**: completed multi-episode downloads
  play the requested episode instead of the largest file, then appear as an
  already-downloaded pack for later episodes from that same backend job.
- **A local stream proxy** that preserves seeking, rewrites tail-`moov` MP4s in
  pure Python, recovers from missing articles, and offers optional Matroska
  remux and fMP4 HLS tiers for large or Dolby Vision files.
- **Self-healing fallback streams** that switch to a verified (same length, matching sampled fingerprints)
  alternate release mid-playback without stopping or rewinding.
- **Optional RustyGet and NZBGet backends** *(beta)* as an alternative to nzbdav, playing
  from an SMB share or a local/mounted folder, with
  [Smart Duplicates failover](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/nzbget-backend/#smart-duplicates-failover)
  to a same-release backup when a download turns out unrepairable. RustyGet
  receives one deduplicated fleet of up to 50 NZBs and chooses by health; the
  NZBGet choice uses only the stock NZBGet API, one NZB per request
  ([how the two differ](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/backends/nzbget/)).

Each feature is documented in full under
[Features](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/).

## Troubleshooting

If NeNeTeePee-Stream-Kodi doesn't appear in TMDBHelper, no results show, or playback fails, see
the [Troubleshooting guide](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/operations/troubleshooting/).
See [CHANGELOG.md](CHANGELOG.md) for release notes.

## Development

Requires [uv](https://docs.astral.sh/uv/) (runs the pinned test/lint toolchain)
and [just](https://github.com/casey/just). Addon runtime code stays Python 3.8+
and pure Python.

```bash
just test          # Run the default unit test suite
just lint          # ruff + black + pylint + vermin
just lint-fix      # Auto-fix lint/format issues
just ci            # lint + test + the Python 3.8 compile check CI runs
just release       # Build plugin.video.nzbdav-<version>.zip
just ship          # Test, then build the release zip
just docs          # Build the documentation site into ./site (strict)
just docs-serve    # Serve the docs site locally with live reload
```

Contributor orientation: [AGENTS.md](AGENTS.md) ·
architecture and internals:
[How it works](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/how-it-works/architecture/) and
[`docs/proxy-architecture.md`](docs/proxy-architecture.md).

### Project structure

```text
repo/plugin.video.nzbdav/     # The Kodi add-on (installed via zip)
  addon.xml                   # Add-on manifest
  addon.py / service.py       # Entry point + background service (stream proxy)
  resources/
    settings.xml              # Kodi settings UI
    lib/                      # Runtime modules (router, search, resolver, proxy, ...)
    language/                 # Localization
docs-site/                    # MkDocs documentation source (GitHub Pages)
mkdocs.yml                    # Docs site config
docs/                         # Contributor deep-dives (proxy internals, DV/HLS notes)
scripts/                      # Addon zip build + PR-review helpers
tests/                        # pytest suite (Kodi mocks in conftest.py)
.github/workflows/            # ci.yml, release.yml, pages.yml (docs), security scans
```

### Releasing

1. Bump `version` in `repo/plugin.video.nzbdav/addon.xml`.
2. Update `CHANGELOG.md` and `repo/plugin.video.nzbdav/changelog.txt`.
3. Run `just lint` and `just test`.
4. Commit, then tag and push: `git tag vX.Y.Z && git push origin main vX.Y.Z`.

The Release workflow builds the zip and creates a GitHub Release, then notifies
the [Appz4Fun Kodi repository](https://github.com/Appz4Fun/Appz4Fun-Kodi-Repo) to
rebuild and republish. Pre-release tags (any tag with a hyphen, such as
`v2.0.0-beta.3`) are published to the Beta channel only. Note that Kodi ranks
`2.0.0-beta.N` higher than `2.0.0`, so beta users auto-update only to a higher base
version; see [AGENTS.md](AGENTS.md#release-checklist).

## Compatibility

| Platform | Supported |
|----------|-----------|
| Kodi | 21 (Omega) and later |
| Python | 3.8+ |
| OS | CoreELEC, LibreELEC, OSMC, Windows, macOS, Linux |
| Architecture | ARM64 (aarch64), x86-64 |
| Dependencies | None (all vendored, no pip required) |

## License

GPLv3. See [LICENSE](LICENSE) for details.


### TMDbHelper player updates

Existing NZB-DAV TMDbHelper players upgrade automatically when the addon service
starts or the updated addon is invoked. No manual player reinstall is needed
after an update. Migration backs up the old player and preserves custom name,
priority, and unrelated fields. A first-time player installation is still done
from addon settings. See [playback identity handoff](docs/scrobbling-handoff.md)
for backend coverage and validation details.
