# Maintaining patch providers

The build catalog (`src/etc/providers.json`) is the common source for manual
planning and scheduled release checks. Each entry describes a selectable provider,
its build script, the script arguments and their app labels, and
(optionally) its scheduled release check.

```mermaid
flowchart TD
    A[Provider catalog] --> B[Scheduled release checker]
    A --> C[Manual or scheduled planner]
    B --> C
    C --> D[Bounded job matrix]
    D --> E[Isolated build targets]
    E --> F[Shared APK release]
```

## Add an app to an existing provider

1. Add the package's APKMirror source to `src/build/helper/apps.json` if it is
   not already present. Keep its source and version constraints specific to the app.
2. Create `src/patches/<selection-key>/include-patches`, `exclude-patches` and
   `exclusive` as needed, using one patch per line. Review the provider's existing
   options in `src/options/`.
3. Add a case or target to the existing provider's build script. For a normal
   APKMirror download, call the existing helpers directly. For example:

   ```bash
   morphe_requirements "SysAdminDoc/HushFeed"
   get_patches_key "tiktok-hushfeed"
   get_apk "com.zhiliaoapp.musically" "tiktok" "apk" || exit 1
   patch "tiktok" "hushfeed"
   ```

   `get_apk` detects compatible versions and accepts optional architecture, DPI
   and minimum Android arguments after the APK type. Keep necessary special
   version selection, split extraction and alternative download sources explicit.
   `morphe_requirements <owner/repo>` downloads the Morphe CLI and latest stable
   patch release.
4. Update `targets` (argument to display label) in the applicable catalog entry.
   Use the empty string as an argument for a script that takes no argument.
   Update `check.assets` with the exact published filenames when the target is
   scheduled.
5. Update download links and relevant FAQ entries.

## Current patch source

This repository builds only stable TikTok APKs with the latest published
HushFeed release. `src/build/hushfeed.sh` retrieves the stable `.mpp` bundle from
`SysAdminDoc/HushFeed`, detects a compatible stock APK version, and applies the
provider's default patch set. Keep the provider catalog, manual workflow choice,
APK check filename, patch selection key, and README link synchronized. Do not
add Beta builds, TikTok Asia, or other patch providers.

The scheduler fetches paginated source releases once per repository and the
shared `all` release's assets once per run. Compatible single-app stable targets
can be batched in groups of up to three; other targets run separately with their
required setup. Targets are isolated
on disk even within a batch. The planner checks the **entire catalog** against
254 patch jobs, reserving two jobs for the scheduled checker and planner.
GitHub's documented matrix limit is [256 jobs](https://docs.github.com/en/actions/reference/limits).

The **Validate patch configuration** workflow checks shell syntax, catalog fields,
manual choices, build script paths and the maximum matrix size without
patching APKs or calling release APIs. Full builds still depend on the external
patch bundles, tools and stock APK sources.

## Update the README download catalog

Keep each app in its own `<details>` panel, with an explicit anchor in its visible
summary and the original app link inside. Copy an existing panel for a new app.
Keep provider links (standalone bold Markdown links or `####` headings),
APK links and any compatibility notes within that panel.
The generator automatically groups multiple top-level providers into collapsible
panels and leaves single-provider apps expanded within their app panel. Keep
Add new architecture links to the corresponding download list item; the
generator refreshes its Obtainium badge using the documented
filenames. For a new download block, use the same list format without a badge;
the generator adds it.

The jump index retains the original app badges in the compact `flat-square`
style. Popular and other app badges stay visible, and A–Z letter links jump to the
first listed app for that letter. The
generator updates the counts and return links automatically. For a new app,
optionally add a branded badge to `APP_BADGES` in the generator; otherwise it
uses the existing generic app pictogram.

Regenerate the compact jump index and download list after editing:

```bash
python3 src/etc/generate_readme.py --output README.md
python3 src/etc/generate_readme.py --check
```

Use the default repository when preparing upstream contributions so Obtainium
imports continue to target the published upstream APKs.
