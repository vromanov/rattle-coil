# Workflows on GitHub

They are for public repositories, where GitHub's standard runners cost nothing. While a repository is private, every
job is skipped.

| File | Runs on | What it does |
|---|---|---|
| [check.yml](../.github/workflows/check.yml) | pull requests and `main`, here and in the repositories that call it | `coil all` with a released Coil. Here also, beside it: Coil from these sources builds itself, and the tests that need no real prover |
| [release.yml](../.github/workflows/release.yml) | a tag `v*` here | drafts a release with Coil's zip |
| [release-program.yml](../.github/workflows/release-program.yml) | called on a tag `v*` of a program | drafts a release with the program's zip |
| [callers/](callers) | | the files that the other repositories take into their `.github/workflows/` |

## What a free runner has

| `windows-2025` | Public repository | Private repository |
|---|---|---|
| processors | 4 | 2 |
| memory | 16 GB | 8 GB |
| disk | 14 GB | 14 GB |
| price | free | from the plan's $12 a month, at $0.010 a minute |

GitHub keeps up to 10 GB of caches for a repository, and drops one that nothing used for 7 days. Sources:
[runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners),
[billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions),
[caches](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching).

## What fits on it

| Step | Needs | On a public runner |
|---|---|---|
| get and unpack Coil's zip | 647 MB to download, 3.2 GB unpacked | 27 s |
| `coil all --again`, 9 libraries of this repository with their planted bugs | 16 GB of memory, as the README asks | 6.6 minutes |
| `coil prepare` | 12 GB of free memory | close to 16 GB, not tried: the zip holds the proved standard library |
| `coil dll` | 10 GB of memory, 25 minutes, Rust nightly | not set up here |
| `coil rattle` | 17 GB of memory | **does not fit** |

So a runner can't make these, and they come from the maintainer's computer: `rattle.exe`, the `antt.dll` that it is
built with, the proved toolchain and the folder `licenses`.

Coil is made for Windows 11. The runner is Windows Server 2025, where the checks run too.

## The check

- A repository names the release that checks it by `coil-version` and `coil-sha256`. The second is the line of that
  release's `SHA256SUMS`.
- The libraries that the crates build from are checked out beside the repository, each at a full commit.
- A pull request takes Coil's kept answers from the cache. So only what changed, and what rests on it, is proved
  again. Coil decides that, not a list of changed files.
- `main` runs `coil all --again`, which takes no kept answer.
- The cache holds the folder `answers`, under the SHA-256 of Coil's zip. A new Coil starts with an empty one.

## A release of Coil

The workflow takes a **seed**: the zip of a release candidate, made on the maintainer's computer. Its toolchain and
licenses go into the release unchanged.

1. If the toolchain changed, make a candidate as [CONTRIBUTING.md](../CONTRIBUTING.md#versions-and-releases) says:
   the version `X.Y.Z-rc.1`, the tag `vX.Y.Z-rc.1`, and a prerelease with the zip and `SHA256SUMS`. Name it in
   `check.yml` and in the callers, so that every repository is checked with it. Else the last release is the seed.
2. Write the seed's address and SHA-256 into `SEED_URL` and `SEED_SHA256` of `release.yml`.
3. Give `CHANGELOG.md` a section `## [X.Y.Z]`. It becomes the notes.
4. Push the tag `vX.Y.Z`.
5. Read the draft release and publish it.
6. Write the new version and SHA-256 into `check.yml` and into the callers.

The run builds `coil.exe` from the tag with the seed's `coil`. It stops if that `coil` would prove the standard library
again. Then it runs `coil all` over Coil's libraries and makes the zip.

## A release of a program

The program's repository takes [callers/diskmap/release.yml](callers/diskmap/release.yml), or one like it. Everything
is built on the runner from the tag, with a released Coil. The zip holds the program, its `LICENSE`, `NOTICE` and
`README.md`, and the texts of Rattle and the port.

## Trust

- Each release zip gets a build provenance. Check one with
  `gh attestation verify FILE.zip -R vromanov/rattle-coil`, or with the program's repository.
- The provenance says which run made the zip. For Coil it doesn't say how the seed's programs and proofs were made.
- Each action is pinned by its commit, and each caller pins the workflow that it calls.
- No secret is stored. The release jobs use the token that GitHub gives each run.
