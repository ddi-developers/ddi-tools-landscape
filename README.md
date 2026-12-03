# DDI Tools Landscape

A curated, interactive landscape of tools for the DDI community. Explore and compare solutions for metadata management, survey design, data transformation, and more — all visualised using Landscape2.

This repository contains the initial version of the DDI Tools Landscape created during the EDDI25 Hackathon.

The landscape is built using [Landscape2](https://github.com/cncf/landscape2), an open-source tool for visualising and exploring technology ecosystems.

## Landscape creation steps

This landscape was created with the following steps:

1. **Install Landscape2**

   curl --proto '=https' --tlsv1.2 -LsSf https://github.com/cncf/landscape2/releases/download/v1.1.0/landscape2-installer.sh | sh

   After installation, you may need to restart your shell session.

2. **Create a new landscape directory**

   landscape2 new --output-dir ddi-tools

3. **(Optional) Sync or copy your landscape directory as needed**

   Use your preferred method (e.g., rsync, scp, or file manager) to move or back up the `ddi-tools` directory between systems.

4. **Build the landscape**

   cd ddi-tools
   landscape2 build --data-file data.yml --settings-file settings.yml --guide-file guide.yml --games-file games.yml --logos-path logos --output-dir build
   python3 scripts/patch_build.py

5. **Serve the landscape locally**

   landscape2 serve --landscape-dir build

   The landscape will be available at http://localhost:8080 by default.

## How to run this landscape from a clone

If you have cloned this repository and want to run the landscape locally:

1. **Install Landscape2** (if not already installed)

   curl --proto '=https' --tlsv1.2 -LsSf https://github.com/cncf/landscape2/releases/download/v1.2.0/landscape2-installer.sh | sh

2. **Navigate to the project directory**

   cd ddi-tools-landscape

3. **Build the landscape**

   landscape2 build --data-file data.yml --settings-file settings.yml --guide-file guide.yml --games-file games.yml --logos-path logos --output-dir build
   python3 scripts/patch_build.py

4. **Serve the landscape locally**

   landscape2 serve --landscape-dir build

   The landscape will be available at http://localhost:8080 by default.

## Building with Docker

Instead of installing landscape2 and Python locally (e.g. on Windows), you can
run the whole pipeline in Docker. `docker/Dockerfile` builds an image with
Python 3, PyYAML and the same landscape2 version as CI (`LANDSCAPE2_VERSION`
in `.github/workflows/deploy-pages.yml`, currently v1.2.0), installed with the
same installer script. The official image
(`public.ecr.aws/g6m3a0y9/landscape2`) is not used because it only publishes
a `latest` tag (currently landscape2 1.0.0), and `scripts/patch_build.py`
only works on the output of the version used in CI.

The image's entrypoint, `docker/landscape.sh`, runs on the repository mounted
at `/landscape`. The Python scripts are not copied into the image, so changes
to them or to the data take effect without rebuilding it.

1. **Build the image** (once, and again whenever `LANDSCAPE2_VERSION` or
   `docker/` changes)

       docker build -t ddi-landscape docker

   The landscape2 version is the default of `LANDSCAPE2_VERSION` in
   `docker/Dockerfile`, which must match the workflow; override it with
   `--build-arg LANDSCAPE2_VERSION=v1.2.0`. The build command warns if the
   image's landscape2 version differs from the workflow's.

2. **Build the landscape** from the repository root

       docker run --rm -v "${PWD}:/landscape" ddi-landscape

   This runs the default `build` command, which
   - regenerates `data.yml`, `guide.yml` and the groups in `settings.yml`
     (`scripts/build_data.py`),
   - deletes `build/` and runs `landscape2 build` into it,
   - patches the result (`scripts/patch_build.py`).

   `${PWD}` works in PowerShell and POSIX shells; in `cmd.exe` use `%cd%`.
   Missing item logos are reported as errors in the log but do not stop the
   build. On Linux, add `--user "$(id -u):$(id -g)"` so the generated files
   are not owned by root.

3. **Serve the landscape**

       docker run --rm -p 8000:8000 -v "${PWD}:/landscape" ddi-landscape serve

   The landscape will be available at http://localhost:8000. Stop it with
   Ctrl+C. Use `build-serve` instead of `serve` to build and serve in one go.

Other commands are run as is, e.g. `ddi-landscape landscape2 --version`
or `ddi-landscape sh` for a shell. The environment variables
`SETTINGS_FILE` (default `settings.yml`) and `PORT` (default `8000`) can be set
with `-e`; when changing `PORT`, change the `-p` mapping too.

The local build is served from the root URL. CI additionally sets the
GitHub Pages `url` and `base_path` in a temporary `settings.pages.yml`, so
the published site differs only in those settings. The image also has no
Chrome/Chromium (to keep it small), so landscape2 skips the landscape
screenshot (`docs/landscape.png` and `.pdf` in the download menu) with a
warning; CI's runner has Chrome and creates it.

### Using Docker Compose

From the repository root, build the image, build the landscape and serve it at
http://localhost:8000 with:

    docker compose up --build

Stop it with Ctrl+C. To build the landscape without serving it, run:

    docker compose run --rm landscape build

Set `PORT` to change the serving port, e.g. `PORT=8080 docker compose up --build`
in POSIX shells or `$env:PORT=8080; docker compose up --build` in PowerShell.

## Editing data

Entries are maintained as one YAML file per item under `tools/`,
`tools-adjacent/`, `apis/`, `portals/`, `members/`, `examples/`,
`profiles/` and `standards/`, rather than directly in `data.yml`. Each
directory becomes a group (tab) in the landscape: DDI-native Tools, APIs,
Portals, Members, Profiles, Examples, DDI-adjacent Tools and Related
Standards. `data.yml`, `guide.yml` and the
`groups` block in `settings.yml` are generated and should not be edited by
hand.

- `tools/` holds **DDI-native tools**: tools with built-in support for a DDI
  standard (e.g. DDI import/export or a DDI-based data model).
- `tools-adjacent/` holds **DDI-adjacent tools**: tools that are relevant to
  DDI adopters (e.g. survey platforms) but do not implement a DDI standard
  themselves. They appear in the landscape but are left out of `guide.yml`,
  which covers only DDI-native tools and community entries. landscape2 shows
  every item of a category in each tab that lists that category, so
  DDI-native and DDI-adjacent tools must never share a category;
  `build_data.py` fails if they do.
- `standards/` holds **related standards**: metadata standards outside the
  DDI family that are often used together with DDI (e.g. Dublin Core, SDMX,
  DCAT). They use their own category, `Related Standards`, which must not be
  shared with tools either (also checked by `build_data.py`). Unlike
  DDI-adjacent tools, they are included in `guide.yml`.

Information about the supported field can also be found here: 
[Landscape2 data.yml](https://github.com/cncf/landscape2/blob/main/docs/config/data.yml)

- `structure.yml` lists the categories and subcategories, in display order.
  An optional `guide` field on a category or subcategory is used as its
  introduction text in `guide.yml`.
- `tools/<tool>.yml` (or `tools-adjacent/<tool>.yml`) holds one tool's data: `category`, `subcategory`, and
  `order` (position within the subcategory), followed by the usual landscape2
  item fields (`name`, `homepage_url`, `description`, `extra`, etc.). A tool
  listed under more than one subcategory (e.g. EpiData Software) gets a
  separate file per placement.

To add, remove, or edit a tool, change the relevant file(s) under `tools/`
or `tools-adjacent/` (and `structure.yml` if you're adding a new category/subcategory), then
regenerate `data.yml` and `guide.yml`:

    python3 scripts/build_data.py

Requires PyYAML (`pip install pyyaml`). Re-run the normal `landscape2 build`
and `scripts/patch_build.py` steps afterwards to rebuild the site.

`build_data.py` appends each `extra.annotations` entry to the item's
description as a separate "Label: value" paragraph. landscape2 shows
descriptions as plain text, so `scripts/patch_build.py` patches the
generated `build/` output so the item detail view keeps those paragraph
breaks and shows each label in bold. It also hides the explore view's "Sort" select,
whose GitHub-based options (stars, commits, contributors) have no data in
this landscape. Run it after every `landscape2 build`;
it fails if run twice on the same build or if a landscape2 upgrade changed
the patched code.

## Publishing to GitHub Pages

`.github/workflows/deploy-pages.yml` rebuilds and publishes the landscape
automatically on every push to `main` (and can be run manually via the
Actions tab). It regenerates `data.yml` and `guide.yml`, runs
`landscape2 build` and `scripts/patch_build.py`, and deploys the result with GitHub's Pages actions.

One-time repository setup: in **Settings → Pages**, set **Source** to
**GitHub Actions**.

## Notes

- Some license information has been updated or generalised.
- Some information is likely out of date but has been kept as-is for reference.
- Information under `annotations` is not directly visible in the landscape UI, but is preserved for external tools or future use.
- In some cases, multiple pieces of information were combined under the same `summary_<key>` field, as there is no perfect equivalency to the original Excel sheet.
- Some keys (e.g., `summary_release_rate`) are used for related but not exact purposes (such as listing supported DDI versions instead of release rate) to make more information visible in landscape cards.
- The guide is generated: an optional introduction per category/subcategory from `structure.yml`, plus each item's name, link and description.
- Many pictures are missing.
- Copilot Chat was leveraged to create the initial versions of files from the original Excel sheet.

## About

- **Author:** Markus Tuominen (FSD), Oliver Hopt (GESIS)
- **Event:** EDDI25 Hackathon
- **Tooling:** [Landscape2](https://github.com/cncf/landscape2)

## Customisation

- Edit `data.yml`, `settings.yml`, `guide.yml`, and `games.yml` to update the content and appearance of your landscape.
- Place SVG logo files in the `logos` directory.

For more information, see the [Landscape2 documentation](https://github.com/cncf/landscape2).

## License

The repository is licensed with [MIT](LICENSE), excluding files in logos directory which are not covered by the license of this repository and instead retain their original copyrights/licenses.
