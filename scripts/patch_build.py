#!/usr/bin/env python3

"""Show annotation paragraphs in landscape2 item descriptions properly.

scripts/build_data.py appends each annotation to the item description as
a separate "Label: value" paragraph. landscape2 inserts descriptions as
plain text, so in the item detail views (modal and detail page) this
script:

* adds "white-space: pre-line" to the description styles, preserving the
  blank lines between paragraphs;
* renders descriptions through __ddiDesc, appended to the bundle, which
  shows the "Label:" of every paragraph after the first in bold.

__ddiDesc builds DOM nodes using textContent, so description data is
never parsed as HTML.

Card previews and their line clamping are left unchanged.

The script also hides the Explore view's Sort select.

Run after every landscape2 build, since the build overwrites build/:

    python3 scripts/patch_build.py [build-dir]

The script fails if an expected snippet is not found. This prevents a
patch from being skipped silently after a landscape2 upgrade or when the
script is run twice on the same build.
"""

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


# CSS-in-JS description styles of the detail modal and detail page.
#
# These use regexes because the whitespace emitted around the template
# literal can vary with the landscape2 build/minification. The patterns
# are anchored to the specific styled-component variables used by the
# description elements.
#
# Each entry is (description, regex pattern, replacement).
STYLE_PATCHES = (
    (
        "desktop description style",
        r"(ww=Z`\s*font-size:\s*0\.9rem\s*!important;)",
        r"\1\n    white-space: pre-line;",
    ),
    (
        "mobile description style",
        r"(Mw=Z`\s*font-size:\s*0\.9rem;)",
        r"\1\n    white-space: pre-line;",
    ),
)


# Description inserts of the same two views.
#
# These are kept as exact replacements so a landscape2 change is not
# silently accepted if the surrounding rendering code changes.
#
# Each entry is (description, old snippet, new snippet).
PATCHES = (
    (
        "desktop description rendering",
        r"_(m,`mt-4 text-muted ${ww}`),f(m,t),f(n,c(A2,",
        r"_(m,`mt-4 text-muted ${ww}`),f(m,()=>__ddiDesc(t())),f(n,c(A2,",
    ),
    (
        "mobile description rendering",
        r"_(u,`mt-4 mb-3 text-muted ${Mw}`),f(u,t),_(d,",
        r"_(u,`mt-4 mb-3 text-muted ${Mw}`),f(u,()=>__ddiDesc(t())),_(d,",
    ),
)


# Appended to the bundle. Function declarations are hoisted, so the
# patched render calls above can use it.
#
# The function returns the text unchanged unless it contains annotation
# paragraphs. Otherwise it returns strings and <strong> nodes, which
# Solid renders directly.
HELPER = r"""
function __ddiDesc(t){if(typeof t!=="string"||!t.includes("\n\n"))return t;return t.split("\n\n").flatMap((p,i)=>{const o=i>0?["\n\n"]:[];const m=i>0&&p.match(/^([^:\n]{1,80}):\s/);if(m){const b=document.createElement("strong");b.textContent=m[1]+":";o.push(b,p.slice(m[1].length+1))}else o.push(p);return o})}
"""


# Appended to the main stylesheet. This hides the Sort select and its
# label in both the desktop toolbar and mobile filters.
#
# Besides Name, landscape2 only offers GitHub-based sort keys such as
# stars, commits, and contributors. Those values are empty here because
# repository data is not collected.
CSS = """
/* DDI: hide sort options */
#sorted, div:has(+ #sorted) { display: none !important; }
"""


# Bundle and stylesheet names contain a per-build hash.
GLOB = "assets/index-*.js"
CSS_GLOB = "assets/index-*.css"


def main() -> None:
    build = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build"

    files = sorted(build.glob(GLOB))
    if not files:
        sys.exit(f"no landscape2 output found in {build}")

    counts = {
        description: 0
        for description, _, _ in STYLE_PATCHES + PATCHES
    }
    patched_bundles = []

    for path in files:
        text = path.read_text(encoding="utf-8")
        new_text = text

        # Patch the CSS-in-JS description styles. Only one occurrence of
        # each is expected; limiting the substitution avoids modifying
        # unrelated styles if the bundle happens to contain similar CSS.
        for description, pattern, replacement in STYLE_PATCHES:
            new_text, count = re.subn(
                pattern,
                replacement,
                new_text,
                count=1,
            )
            counts[description] += count

        # Patch the description rendering.
        for description, old, new in PATCHES:
            count = new_text.count(old)
            if count:
                counts[description] += count
                new_text = new_text.replace(old, new)

        if new_text != text:
            if "__ddiDesc(t())" in new_text:
                if "function __ddiDesc(" in new_text:
                    sys.exit(
                        f"{path.relative_to(build)} already contains "
                        "__ddiDesc"
                    )

                new_text = (
                    new_text.rstrip("\n")
                    + "\n"
                    + HELPER.lstrip("\n")
                )

            path.write_text(new_text, encoding="utf-8")
            patched_bundles.append(path)
            print(f"patched {path.relative_to(build)}")

    missing = [
        description
        for description, count in counts.items()
        if count == 0
    ]

    for description, count in counts.items():
        print(f"{count:3d}x {description}")

    # Check all JavaScript patches before modifying the stylesheet. This
    # avoids partially patching a build if landscape2 changes again.
    if missing:
        sys.exit(
            "not found (already patched, or landscape2 changed): "
            + "; ".join(missing)
        )

    if not patched_bundles:
        sys.exit("no landscape2 JavaScript bundle was patched")

    css_files = sorted(build.glob(CSS_GLOB))
    if not css_files:
        sys.exit(f"no landscape2 stylesheet found in {build}")

    for path in css_files:
        text = path.read_text(encoding="utf-8")

        if CSS.strip() in text:
            sys.exit(f"{path.relative_to(build)} already patched")

        path.write_text(
            text.rstrip("\n") + "\n" + CSS.lstrip("\n"),
            encoding="utf-8",
        )
        print(f"patched {path.relative_to(build)}")


if __name__ == "__main__":
    main()
