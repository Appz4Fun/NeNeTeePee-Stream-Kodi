# Search and indexers

When you play a title, NeNeTeePee-Stream-Kodi searches every enabled provider, merges the
results, removes duplicates, and hands the combined list to the
[filtering and ranking](quality-filtering.md) stage.

## Provider types

You can enable any combination of three provider types. If none is enabled,
TMDBHelper playback tells you so instead of searching. NeNeTeePee-Stream-Kodi's own search
menu and `plugin://` play URLs always query NZBHydra2, even when **Enable
NZBHydra2** is off.

!!! tip "Recommended: use NZBHydra2"
    Rather than adding every indexer's Newznab API key on NeNeTeePee-Stream-Kodi's
    **Indexers** tab, run [NZBHydra2](https://github.com/theotherp/nzbhydra2)
    and point NeNeTeePee-Stream-Kodi at it. Hydra gives you a much better interface for
    managing indexers and searches, and it's highly configurable: per-indexer
    limits, categories, and priorities, all in one place. You don't lose
    the indexer label: NeNeTeePee-Stream-Kodi shows which indexer each result
    came from in the results list's **Indexer** column.

### NZBHydra2

NeNeTeePee-Stream-Kodi queries NZBHydra2's Newznab XML API and shapes each query to the
search capabilities (caps) Hydra advertises. It fetches those caps on first
search and caches them. After changing Hydra's URL or its indexers, refresh
them from **Manage Indexers → Refresh NZBHydra2 Caps** on the **Indexers** tab.
That button stays greyed out until **Enable direct Newznab indexers** is on.
Until you refresh, NeNeTeePee-Stream-Kodi searches a changed URL with a default query shape.

For episodes, NeNeTeePee-Stream-Kodi prefers a TVDB id, then an IMDb id; for movies it uses
the IMDb id. If the first query returns nothing, it retries with a plain title
search, so a missing or mismatched id doesn't leave you with zero results.

After selection, backup discovery reuses a snapshot of the initial response,
including same-title rows retained before picker filtering. It never starts
another Hydra search. Uploads Hydra hid from that response are unavailable as
backups; NZB downloading and deduplication still run after selection.

### Prowlarr

NeNeTeePee-Stream-Kodi queries Prowlarr's native search API, which returns JSON. Because
Prowlarr's native search binds ids inside the query text rather than as separate
parameters, NeNeTeePee-Stream-Kodi embeds them as tokens (`{tvdbid:…}`, `{imdbid:…}`,
`{season:…}`, `{episode:…}`) alongside the cleaned title. For episodes it
prefers the TVDB id over the IMDb id. If an id-keyed query returns nothing,
NeNeTeePee-Stream-Kodi retries by title, keeping the season and episode tokens.

!!! info "Prowlarr contributes Usenet results only"
    NeNeTeePee-Stream-Kodi keeps only releases whose protocol is **usenet**. Torrent results
    from Prowlarr are silently dropped. A torrent-only indexer in your Prowlarr
    indexer list contributes nothing.

Set **Prowlarr Indexer IDs** to a comma-separated list of the indexers to
query. It's required: with an empty list, NeNeTeePee-Stream-Kodi skips Prowlarr entirely.

### Direct Newznab indexers

If you don't run Hydra or Prowlarr, connect directly to individual Newznab
indexers. NeNeTeePee-Stream-Kodi queries them in parallel (up to four at a time, 15 seconds
per request, 20 seconds for the whole batch) and shapes each query to that
indexer's caps when it has them. NeNeTeePee-Stream-Kodi skips an indexer that times out or
fails, and the others still return results.

You can configure them in two ways, both on the **Indexers** tab:

- **Popular indexers:** built-in rows for NZB.su/NZB.life, NZBGeek, NZBFinder,
  NZBPlanet, DrunkenSlug, and DOGnzb. Enable one, enter its API key, done.
- **Manage Indexers:** a dialog for adding any Newznab indexer from a larger
  preset catalog (22 well-known indexers) or a fully custom URL, and for
  testing, editing, turning on or off, and deleting them.

The **Manage Indexers** dialog fetches caps before it saves a new indexer,
validates each URL, re-fetches caps when you change a connection, and asks for
confirmation before you delete your last enabled indexer. The first time you
open it, it copies any complete rows from the **Indexers** tab into its list;
from then on the managed entry wins over the tab row with the same ID.
**Test Direct Indexers** checks caps for every enabled indexer.

!!! info "Beta feature"
    **Manage Indexers** was added in 2.0.0-beta.1 and is available on the
    [Beta channel](../getting-started/beta-channel.md).

<!--
Screenshot placeholder. Capture the Manage Indexers dialog showing the
top-level list (Add Newznab Indexer, Refresh NZBHydra2 Caps, and per-indexer
entries).
To add: save it as docs-site/images/manage-indexers.png, then replace this
comment with:  ![Manage Indexers dialog](../images/manage-indexers.png)
-->

## TV and movie IDs

Id-keyed searches are far more accurate than title searches. TMDBHelper
normally passes the ids NeNeTeePee-Stream-Kodi needs, and they are used directly. When one is
missing and you've set **TMDB API key (optional, movies and TV)** on the
**Indexers** tab:

- **Episodes:** NeNeTeePee-Stream-Kodi looks up the show's TVDB id from its TMDB or IMDb id,
  because many indexers key TV on TVDB ids. All providers share the one lookup.
- **Movies:** when only a TMDB id is available, NeNeTeePee-Stream-Kodi converts it to the
  movie's IMDb id.

NeNeTeePee-Stream-Kodi caches successful lookups on disk. If you have no key or a lookup
fails, the search uses the IDs and title it already has.

!!! info "Beta feature"
    TVDB lookup for episodes was added in 2.0.0-beta.1 and is available on the
    [Beta channel](../getting-started/beta-channel.md).

## How results are combined

```mermaid
flowchart LR
    H[NZBHydra2] --> M[Merge]
    P[Prowlarr] --> M
    D[Direct indexers] --> M
    M --> DD[De-duplicate by download link]
    DD --> R[Combined result list]
```

- When more than one provider is enabled, NeNeTeePee-Stream-Kodi searches them at the same
  time. It logs and skips a provider that fails. You only see its error if
  every provider failed and nothing came back.
- NeNeTeePee-Stream-Kodi asks each provider for up to **Max results** (on the **Sorting**
  tab) results.
- Each provider normalizes its results into a common shape: title, download
  link, size, indexer name, post date, and age.
- **De-duplication is by download link.** The first occurrence of a link wins.
  A release that two providers return with *different* download URLs appears
  twice. This is intentional because those are genuinely different downloads.
- A result with no download link is dropped, because it can't be played.

## Search caching

Searches are cached so that re-opening the same title is instant. The cache
duration is the **Cache duration** setting on the **Advanced** tab, in minutes
(default 30; set to `0` to turn it off). Only successful, non-empty searches are
cached. The cache stores the raw, pre-filter results, so changing your filter
or sort settings takes effect immediately without a new search. Clear it any
time from the add-on's main menu (**Clear Cache**).

The cache applies to the TMDBHelper player and to NeNeTeePee-Stream-Kodi's own
plugin search and play routes, so replaying a title within the window reuses the
earlier search instead of querying the indexers again.

### Search one title again

Within the cache window a title lists the same stored answer each time you
open it, so a release posted since then does not show. To ask the indexers
again for just that title, press Back (or ++esc++) in the release list. It
opens a menu instead of closing the list:

![The menu Back opens over the release list](../images/picker-back-menu.png)

| Choice | What happens |
| --- | --- |
| **Quit** | The list closes and nothing plays, as Back always did. The stored search stays, so the next open is instant. |
| **Quit & drop cache** | The list closes and the stored search for this title is deleted. A toast says "Search cache dropped for this title", and the next open of the title searches the indexers again. Every other title keeps its stored search. If the file cannot be deleted, the toast says "Could not drop the search cache for this title" and the stored search stays. |
| **Cancel** | The menu closes and you are back in the list, for a Back pressed by mistake. Back on the menu itself does the same. |

```mermaid
flowchart TD
    list([Release list]) -- Back or Esc --> menu{Quit the release list?}
    menu -- Quit --> keep[List closes<br/>stored search kept]
    menu -- "Quit & drop cache" --> drop[List closes<br/>this title's stored search deleted]
    menu -- Cancel, or Back --> list
    keep --> cached([Next open: instant, same list])
    drop --> fresh([Next open: searches the indexers again])

    classDef main fill:#1b1714,stroke:#cfa6f2,color:#f1eae2
    classDef done fill:#1b1714,stroke:#6cc9b4,color:#f1eae2
    classDef other fill:#1b1714,stroke:#b3a79b,color:#f1eae2
    class list,menu,drop main
    class cached,fresh done
    class keep other
```

Here Back is first answered with Cancel, then with **Quit & drop cache**. The
same title is opened again: it is searched afresh, and the list gains a
release that was posted after the first search.

![Back, Cancel, then Back and Quit & drop cache; the next open searches again](../images/picker-back-menu.gif)

Only the search is dropped. Finished downloads, the NFO and MediaInfo texts
already read, and the parsed release names are kept, so the new search is no
slower than a first one. With **Cache duration** set to `0` nothing is stored,
so there is nothing to drop and Back closes the list at once. The
[StreamNZB](streamnzb-backend.md) list also closes at once: it asks StreamNZB
every time and stores no search.

For the internal mechanics, including the query planner, caps handling, and the exact
result fields, see [How it works → Search pipeline](../how-it-works/search-pipeline.md).

## Kodi Indexers screenshots

![NZBHydra2 and Prowlarr settings in Kodi](../images/kodi/indexers-01.png)

![Direct and custom indexers and the optional TMDB API key](../images/kodi/indexers-09.png)

These are Kodi screens from the 2.0.0-beta.3 settings layout, with example credentials. The [Indexers tab guide](../settings/indexers.md) includes the intervening scrolled screens and explains every provider switch, endpoint, key, indexer ID list, and action. For long values, use [phone copy and paste](../getting-started/phone-remote.md). Follow [TMDB API setup](../getting-started/tmdb-api.md) for the optional identity-lookup key.

StreamNZB manages its indexers on the server. If it uses NZBHydra2 as its only Newznab endpoint, follow the [duplicate age threshold recommendation](streamnzb-backend.md#nzbhydra2-as-the-only-streamnzb-indexer) so Hydra does not hide same-release copies before StreamNZB receives them.
