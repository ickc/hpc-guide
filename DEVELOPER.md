# Developing this site

The site is built from `src/` by [para.site](https://github.com/ickc/parasite)
(`src/parasite.toml`), with [pixi](https://pixi.sh) providing the toolchain. It was a
[Quarto](https://quarto.org) website until December 2026; para.site's quarto theme
builds the same pages, so what is said below of Quarto's behaviour holds of the site's. Everything below runs through
pixi tasks, so `pixi install` is the only setup step.

| Task | What it does |
| --- | --- |
| `pixi run build` | build the site into `src/output` (only what changed) |
| `pixi run preview` | rebuild on save into `src/output`, serving nothing |
| `pixi run serve` | the same, served at <http://localhost:5500/> with live reload |
| `pixi run format` | normalise markdown and derive permalinks |
| `pixi run format-check` | fail if anything is unformatted — this is what CI runs |
| `pixi run linkcheck` | check the rendered site's links with lychee |
| `pixi run reuse-lint` | check that every file has a licence (CI runs this too) |
| `pixi run test-examples [NAME...]` | run the examples' tests on a Slurm login node; see [Examples](#examples-and-their-tests) |
| `pixi run clean` | remove generated files |

## Deployment

The site is served by [Cloudflare Pages](https://pages.cloudflare.com) at
<https://hpc.kolen.dev>. It is not a GitHub Pages site, so nothing here needs a
`.nojekyll` marker or a `docs/` directory committed to the repository — the
rendered output stays untracked and is uploaded straight to Cloudflare.

`.github/workflows/ci.yml` does the whole thing on a push to `main`:

1. **lint** — `pixi run format-check` and `pixi run reuse-lint`.
2. **build** — `pixi run build`, then `pixi run linkcheck-except-429`, then
   uploads `src/output` as an artifact.
3. **deploy** — downloads that artifact and hands it to
   `wrangler pages deploy --project-name=hpc-kolen-dev`.

The build runs once and the deploy is gated on both checks, so a formatting or
link failure stops the publish. Pull requests run steps 1 and 2 only.

That link check runs against the freshly built `src/output` on disk, never
against the deployed site, which is why `lychee.toml` drops `sitemap.xml` and
`robots.txt` from the crawl: they contain only absolute self-references, so
fetching them would report on whatever is already live rather than on the
output about to be published. For the same reason the linkcheck tasks pass
`--root-dir`: the not-found page links from the site root rather than
relatively (see below), and without a root directory lychee cannot resolve a
`/`-prefixed link against a local file. It has to be an absolute path, so it
lives in the pixi task rather than in `lychee.toml`.

The credentials — `CLOUDFLARE_API_TOKEN` (scoped to *Cloudflare Pages: Edit*)
and `CLOUDFLARE_ACCOUNT_ID` — live in the repository's `production`
**environment**, not in its repository secrets. That is why the deploy job
declares `environment: production`: a job that does not name the environment
cannot read them, and `secrets.CLOUDFLARE_API_TOKEN` silently expands to the
empty string rather than failing outright.

## Shared configuration

`src/shared.scss`, `src/_mobile-toc.html`, `src/_paragraphic.html` and
`src/graph.md` came from [ickc/quarto-template](https://github.com/ickc/quarto-template),
the author's Quarto sites' template, and are this site's own now. Its settings are in
`src/parasite.toml`, its own styles in `src/custom.scss`, loaded after
`src/shared.scss`; the two are the source of the compiled Bootstrap themes in
`src/_para/site_libs/`.

## Fonts

`src/shared.scss` names the families, `src/parasite.toml` links the stylesheet
that declares them, and [font.kolen.dev](https://font.kolen.dev) serves both
that stylesheet and the faces behind it:

```scss
// src/shared.scss
$font-family-base: 'TeX Gyre Schola', Georgia, 'Times New Roman', serif;
$font-family-monospace: 'JetBrains Mono', SFMono-Regular, Menlo, ..., monospace;
```

```html
<!-- src/parasite.toml, [theme.vars] header-includes -->
<link rel="preconnect" href="https://font.kolen.dev">
<link rel="preconnect" href="https://font.kolen.dev" crossorigin>
<link rel="stylesheet" href="https://font.kolen.dev/assets/faces.css">
```

That site is [ickc/font](https://github.com/ickc/font), the same author's
multilingual font pattern, deployed to Cloudflare Pages, and it publishes those
stylesheets as a [documented
distribution](https://font.kolen.dev/#using-these-fonts-on-another-site) rather
than only as a demo of one. Two properties of the deployment are what make it
usable from here: Pages answers with `access-control-allow-origin: *`, which a
cross-origin font fetch requires, and the `url()` references inside the
stylesheet are relative, so the `.woff2` files follow from that origin without
anything being copied into this repository.

**`faces.css`, not `fonts.css`.** The two differ in what they assert.
`faces.css` is the `@font-face` declarations and nothing else. `fonts.css` is
that file plus the rules that make *font.kolen.dev itself* use them — families
on `body`, `code` and `:lang()` — plus an `@import` of Google Fonts' Noto Sans
TC. This site has already decided what its elements are set in, through the
Bootstrap variables above, and renders no Traditional Chinese, so `fonts.css`
would only add a third-origin stylesheet request per page load and a cascade to
argue with.

**From the head, not from `custom.scss`.** An `@import` in the SCSS ends up
inside the compiled theme bundle, so a browser cannot discover the faces until
it has downloaded and parsed that bundle, and cannot start the `.woff2` files
until it has parsed the stylesheet that arrives after it. A `<link>` in the
head is found by the preload scanner during the initial parse instead, so the
stylesheet is fetched alongside the theme bundle rather than behind it.

**Both `preconnect` lines**, and not because the origin is written twice by
mistake. A font fetch is anonymous-mode CORS and gets a connection pool of its
own, so the `crossorigin` line is the one that warms the font requests; the
stylesheet request is credentialed, uses the other pool, and happens first.
Either line alone leaves half the connection cost in place. This is the
two-line form Google Fonts publishes, for the same reason.

Setting the families through the SCSS variables rather than in a `body` rule is
what makes the navbar, sidebar, headings, buttons and the syntax highlighter
come out in the same font: Bootstrap builds all of them from
`--bs-body-font-family` and `--bs-font-monospace`.

**`$web-font-path: false`**, because flatly and darkly bring a web font of their
own. Both open their compiled bundle with an `@import` of Google Fonts' Lato,
and the variables above leave nothing set in it — but an `@import` is fetched
whether or not anything matches the family, so a third origin would be on the
critical path of every page load for a font no element asks for. Bootswatch
guards that rule with `@if $web-font-path`, so setting the variable to `false`
in `shared.scss` drops it from both bundles. `$mermaid-font-family` follows it,
because Quarto derives that one from the theme's `$font-family-sans-serif` —
the same Lato stack — and diagram labels are body text set in a picture, so they
should be in the body family rather than in a font the page no longer fetches.

`faces.css` declares Greek, Hebrew, Chinese and math faces too. Those cost
nothing: an unmatched `@font-face` is never fetched, and this guide is in
English, so a browser downloads only the four Schola faces and the four
JetBrains Mono ones.

The families are repeated in `shared.scss` rather than read from the
`--font-body` and `--font-code` custom properties `faces.css` also exports.
Those would work, but an undefined `var()` is invalid at computed-value time:
if font.kolen.dev were unreachable the declaration would be thrown out whole,
taking the Georgia and Menlo fallbacks with it. Naming the families keeps the
fallback chain a local fact.

### What that origin promises, and what it does not

Depending on someone else's deployment is a trade, and it is worth knowing
which half of it is written down. The two stylesheet paths, the family names
they declare and the two custom property names are fixed. A font file is never
replaced in place: an updated face is published under a new filename with the
stylesheet pointed at it, which is what lets the `.woff2` files be served
`max-age=31536000, immutable` — the eight faces this guide actually fetches
come to about 610 KB, and a returning visitor refetches none of it — while the
4 KB stylesheet in front of them stays short-lived and bustable.

What there is not is a version to pin. Everyone gets the same two URLs, so a
face added, dropped or moved to a newer upstream release arrives here once the
stylesheet's cache entry expires. Reckon on four hours rather than the hour
`faces.css` asks for: Cloudflare serves whichever is higher, the origin's
`max-age` or the zone's Browser Cache TTL, and that zone is on Cloudflare's
four-hour default.

Family names survive such a release. Metrics are not promised with them. An
upstream release may change advance widths, x-height or vertical metrics, and
nothing on either side would catch it — `$font-size-base` and
`$line-height-base` in `shared.scss` are tuned against the current Schola, and
they are what would show it. In exchange this repository carries no font files
and no licence files, since the copy a visitor's browser receives comes from
font.kolen.dev and the OFL and GUST licence texts are published there beside
the faces.

If that trade ever stops being acceptable, the escape hatch is documented:
`src/assets/` in ickc/font is self-contained, licence files included, and
copying it into `src/` here makes this site decide for itself when its fonts
change — and makes it the party doing the distributing, which is what brings
those licence files along.

## How pages are laid out

Every folder under `src/` is a section, and every section looks the same:

```
src/parallel/
  index.md         section intro + a listing of the folder
  10-intro.md      content
  20-threads.md    content
  80-workflows.md  content
```

There are exactly two kinds of file in a section, and `pixi run format-check`
rejects anything else:

- **`index.md`** — a short intro plus a `listing` that enumerates the folder. It
  holds no content of its own; a section with only one page still gets an
  `index.md` and a separate `10-intro.md`, so no folder is a special case.
- **`NN-name.md`** — a content page. The two-digit prefix sets the order.

`src/404.md` is the one page outside that scheme; see below.

### Adding a page

Drop in a new `NN-name.md` with a `title`, then run `pixi run format`. Nothing
else needs editing: the sidebar picks it up through an `auto` glob in
`src/parasite.toml`, and the section's `index.md` listing picks it up through its
own glob. Leave gaps in the numbering (10, 20, 30) so pages can be inserted
without renumbering.

A section can also hold a subsection: a subfolder laid out the same way, with
its own `index.md` and `NN-name.md` pages, listed in the part's sidebar entry
and in the `contents` of the part's `index.md` listing. In such a part,
`src/parasite.toml` lists the part's own pages and subsections in order,
since an `auto` glob cannot place a folder between two pages; inside the
subsection, an `auto` glob still picks up new pages. Elsewhere,
`src/parasite.toml` only names the sections and their order, and never
lists individual pages.

### The not-found page

`src/404.md` is built to `output/404.html`, and Cloudflare Pages serves it — with a
404 status — for any URL that matches no file. Its presence in the output root
is the whole configuration: Pages infers a project's not-found behaviour from
the files it is given, and a site with no `404.html` falls back to answering
with `index.html` instead, which is why an unknown URL used to land on the home
page.

It is exempt from the `NN-` rule, and `bin/md_formatter.py` names the exemption
in `UNNUMBERED_STEMS`. The exemption is not a convenience: the filename *is* the
contract with Pages here, exactly as `index.md` is with Quarto, so a page named
by contract cannot also carry an order prefix. It gets no `output-file` either,
for the same reason. Being outside every section, it appears in no sidebar and
no listing, and Quarto keeps it out of `sitemap.xml` and the search index.

The one thing to know when editing it: because it is served at URLs of any
depth, Quarto writes its links and assets from the site root (`/mpi/index.html`)
rather than relatively, which it can only do because `url` is set in
`src/parasite.toml`. Links in the source are still written the normal way, to the
source file — Quarto handles the rest.

## The permalink contract

The `NN-` prefix orders the sidebar and listings, but it must not reach the URL
— otherwise reordering a page would break every link to it. So each content
page declares the name it renders to:

```yaml
---
title: "Workflow managers"
output-file: workflows
---
```

`src/parallel/80-workflows.md` then renders to `parallel/workflows.html`.
Renumbering the file changes nothing that anyone can link to.

Two details matter:

- **The extension is omitted.** Quarto appends the one belonging to each output
  format. With `output-file: workflow.html`, adding a PDF format would render
  `workflow.html.pdf`.
- **You do not write this by hand.** `pixi run format` derives it from the
  filename. It cannot be a Quarto filter: Quarto resolves output paths before
  any filter runs, so the value has to be in the source before the render
  starts.

## Moving a page

The filename is the contract for the URL, so moving or renaming a page changes
its address, and every link someone has made to it breaks. Whenever a page's URL
changes (a different folder, or a different name after the `NN-`), the page gets
`aliases:` in its front matter with the old path, relative to the new location,
and Quarto writes a redirect page there:

```yaml
---
title: "Threads and oversubscription"
output-file: threads
aliases: [../running-jobs/oversubscription.html]
---
```

The same goes for the `index.md` of a section that is removed or renamed.
Renumbering alone changes no URL and needs no alias. After a move, run
`pixi run format` (it rewrites `output-file`), build, and open each old URL under
`src/output/` to check that it redirects.

## Linking between pages

Link to the **source** file, not the rendered one:

```markdown
be careful about [oversubscription](20-threads.md)
```

Quarto resolves that to the target's output path — honouring `output-file` — and
rewrites it with the right relative depth. Linking to `threads.html`
directly would bypass that and break when a page moves.

## Examples and their tests

Code a page shows is a real file under `src/examples/<name>/`, so the page shows
exactly what runs. A page embeds it with the `include` attribute of
[panclude](https://github.com/ickc/panclude) (vendored as
`src/filters/panclude.lua`, and registered in `src/parasite.toml`), with a path relative to
the page:

````markdown
``` {.bash include="../examples/hello/job.sh"}
```
````

`project.resources: examples/**` publishes the example files as they are, so a
page can also link to one as a download. There are no `.md` files in
`src/examples/`: they would be rendered as pages, and the formatter would reject
them. Whatever there is to say about an example goes on the page that embeds it.

Each example directory is also a test. The contract:

- `test.sh` sources `../common/testlib.sh`, runs the example on the cluster
  and checks the result. It exits 0 when the example works, 1 when it does not,
  and 77 when it cannot run here (a missing prerequisite, and also no Slurm at
  all).
- A batch-job example is run with `batch job.sh`, which does `sbatch --wait`
  from the example's directory, fails unless the job exits 0, and leaves the
  job's output in `$OUT`; then `expect_output REGEX` checks it. For anything
  else `testlib.sh` has `submit`, `wait_running`, `retry`, `background` and
  `at_exit`, and cancels every job it submitted when the test ends.
- Slurm options come from the environment (`SBATCH_ACCOUNT`,
  `SBATCH_PARTITION`, ...), never from the scripts or the tests. The tests set
  a ten-minute time limit (`SBATCH_TIMELIMIT`) and wait up to 15 minutes in the
  queue (`QUEUE_TIMEOUT`).
- An example that needs packages beyond bash and the Python standard library
  says so with an `environment.yml` or `pixi.toml` in its own directory, and
  keeps them out of the site's own pixi workspace.
- Job output goes to `~/.cache/hpc-guide-examples/`, and is kept there only when
  a test fails. A `*.out` written into an example directory by running it by
  hand is gitignored.

`pixi run test-examples` runs every `src/examples/*/test.sh` in parallel on a
Slurm login node and prints PASS, FAIL or SKIP for each, with the log of
every one that did not pass; `pixi run test-examples hello mpi` runs only those.
CI never runs them, since it has no cluster, so a change to an example is
tested by hand on one before it is merged.

## Licence

The text of the guide (`src/**/*.md`, the README and this file) is CC BY-SA 4.0.
Everything else, meaning the example scripts, `bin/`, the workflow and the
configuration, is BSD-3-Clause. Both are copyright 2026 Kolen Cheung, the vendored
`src/filters/panclude.lua` included. `REUSE.toml` maps paths to licences following the
[REUSE](https://reuse.software) specification, `LICENSES/` holds the texts, and
`pixi run reuse-lint` (in CI) fails on a file without one. A new kind of file
that is prose needs a line in `REUSE.toml`; the rest is covered by default. The
root `LICENSE` is the BSD-3-Clause text, kept there for GitHub to detect.

## The formatter

`bin/md_formatter.py` normalises each file's body by round-tripping it through
pandoc, and derives `output-file` from the filename under
`--derive-output-file`. It is generic: it takes files, directories, or globs,
and forwards filters to pandoc with `-F`.

### Pandoc is not a formatter

Pandoc is a converter, and using it as a markdown formatter is an abuse of it.
It is a routine and useful abuse, but only if you know the limitations going in:

- **It escapes aggressively on round trip.** A bare `$` comes back as `\$`, a
  bare `>` as `\>`, bracketed text as `\[like this\]`. This is simply what
  pandoc does, not a diagnosis of the source.
- **Formatting detail is barely configurable.** Fenced code is written as
  ``` ``` sh ``` with a space; a non-breaking space is inserted after an
  abbreviation, so `i.e. x` becomes `i.e.\u00a0x` and is invisible in an editor.
  Neither is adjustable.

- **Tables are pinned to pipe tables.** Left to itself, pandoc rewrites a table
  wider than `--columns` as a multiline table, and recomputes its column widths
  from its own previous output, so a second run changes the file again. The
  formatter turns the other table extensions off in its output format, which
  leaves pipe tables as the only way pandoc can write one.

The lack of knobs is the point, in the same way it is the point in Black: there
is one canonical form, so nobody argues about style in review. Take the whole
package or use something else.

### Reading the escapes

An escape is not by itself a sign that anything is wrong — see above, pandoc
escapes whether or not it needs to. It is worth a case-by-case look, though, and
the question to ask is whether the plain text is carrying structure that the
document could carry properly instead. Where it is, create the structure:

- `[TIPS]` was a literal marker standing in for an admonition. It is now a
  `::: {.callout-tip}` block, which Quarto renders as a real Tip.
- `$HOME` in prose was a shell variable written as words. It is now a code span.

Where the answer is no, leave the escape alone. It renders identically.

### Front matter

YAML front matter is deliberately kept away from pandoc. Pandoc parses metadata
values as markdown and re-escapes them on the way out, so a listing's
`contents: "*.md"` comes back as `contents: \*.md`. Here the escape does break
things, because the site parses front matter as YAML rather than through pandoc (as
Quarto did), and so reads the backslash literally: the listing's `contents` is
`\*.md`, the glob matches nothing, and the section listing
renders empty with no error. Pandoc also sorts metadata keys and drops quoting.

So only the body round-trips; the front matter is copied through untouched apart
from `output-file`.

Formatting is expected to change nothing about the rendered site.
