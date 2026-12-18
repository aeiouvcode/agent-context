# Fleet deploy kit

Written 2026-12-18, after two pages shipped through the same gate. This is the
canonical procedure that put `stillwater-harbor` and `flipside` live, the numbers
each ship produced, and the three mistakes that cost the most time tonight. Page
mirrors may carry a snapshot of this; this file is the authority.

## 1. The bar before any deploy

A page ships when it clears all seven gates: a critic pass at 9.5 with no axis
below 9, no regression against the live build on any axis, security and secret
scans clean, phone and desktop design reviews, measured numbers only, and a
real-touch run of the core loop at Pixel portrait with frames. A gate that cannot
be evaluated waits.

Two of the seven can be closed by a harness rather than a person. A core-loop run
driven by trusted CDP touch at 412x915 DPR 2, with frames at every step and the
page's own state read back, is what closed stillwater's touch gate. It took two
runs to be convincing, which is the standard: one run that happens to work is not
evidence.

## 2. The sequence

1. **Pre-flight, from the refs.** `git merge-base --is-ancestor <old> <new>`,
   `git rev-list --count <old>..<new>`, and `git ls-remote <public repo> refs/heads/main`
   so the push is against the tip that exists now and not the one you remember.
2. **Push with the askpass helper, never a token in a URL.**
   `GIT_ASKPASS=$HOME/.gitbin/askpass.sh git push https://github.com/aeiouvcode/<repo>.git <sha>:refs/heads/main`
   No force, no ref rewriting, ever. The helper answers the username prompt with
   `x-access-token` and the password prompt from the vault file it reads.
3. **Poll the served bytes every 5 s from the push.** Hash the entry file on the
   wire and stop when it equals the committed file's hash. The interval between
   the last miss and the first match is the build-and-serve time, and it is
   corroborated by GitHub's own record, never by the poll alone.
4. **Read GitHub's build record** for the commit:
   `GET /repos/aeiouvcode/<repo>/pages/builds/latest`, with the token passed as a
   header read from stdin, never in argv or a URL. It gives `created_at`,
   `updated_at` and `duration` in ms.
5. **Verify nothing else changed.** `git diff --name-only <old> <new>` must be the
   paths you meant to ship, and the other paths' blob ids must be identical on
   both trees.
6. **Read the deployed page back**, per asset, at the widths that matter, with the
   numbers you claim. A push that returns success proves what was sent.

## 3. What each ship produced

### stillwater-harbor, 2026-12-18

    first deploy   main ee7064d, served index.html a9811b45, 19,883 B, build 45 s
    second deploy  main 8128bf0 / tree 65b7f704, served index.html a82ea310, 20,152 B
    build record   commit 8128bf0, created 03:22:20Z, updated 03:23:23Z, duration 63,188 ms
    poll           old page still served at t+65 s, new page at t+70 s
    live           https://aeiouvcode.github.io/stillwater-harbor/
    revert         63a11b406f46503cf1cd13fb75ee06a06066ddc2, tree c9792ab5, unreferenced
    CSP pins       importmap UR7aNijA71DLmKa9nJJox9Cu2DZwldH1B4sxUNxawA8=
                   module    tbN9BpbjkG7TU4Ygaq7F3FS8LJlgkF5uA3tIj2148OA=
                   style     /cClWI/MkyEAueifNfNSFK6gD+PDqmE3v4F/8hQ7jdk=
    push command   GIT_ASKPASS=$HOME/.gitbin/askpass.sh \
                     git push https://github.com/aeiouvcode/stillwater-harbor.git 8128bf0:refs/heads/main

### flipside, 2026-12-18

    deploy         main ca3ab8c / tree 201cb7d2
    served         index.html fdccbe60, 26,072 B | app.js 93ada32c | styles.css 3a33ce1d
    build record   commit ca3ab8c, created 03:01:23Z, updated 03:02:01Z, duration 38,200 ms
    poll           all three assets matching at t+40 s, last miss at t+35 s
    live           https://aeiouvcode.github.io/flipside/
    revert         48ff9ebd74a167c64cb44b659ea4d05cf36a4332, tree 071effc3, unreferenced
    note           this page's entry file alone cannot prove a deploy, because the
                   change that shipped was in a linked stylesheet and a linked module

Build times tonight: flipside 38.2 s, stillwater 45 s and 63.2 s. Treat a build
under 90 s as expected and a build that never lands as a failure to investigate,
not as slowness.

## 4. The serve signals, and what is not one

- the served entry file's sha256 equals the committed file's sha256: the only
  signal that proves the exact bytes
- every linked asset hashed on its own, because a stylesheet or module change is
  invisible to an entry-file check
- a string that only exists in the new build present, and a string that only
  existed in the old build absent
- **a control, not a signal:** the CSP meta tag. It is byte-identical across trees
  on these pages, so it cannot tell old from new. It is checked to prove the
  policy survived, and a pass on it is not evidence of the new build.
- the rendered read-back: the numbers you claim, measured on the live origin, at
  the widths you claim them for

## 5. The push route: the token in the vault, the helper in the environment, never a URL

The route that pushed every ref tonight. It is short because every longer version of it leaks.

- **The token lives in exactly one file**, the vault file, and nothing else reads it:
  `/home/sandbox/.vault/github-push-token-<account>-<hash>/password`.
- **A one-line askpass helper prints it** and does nothing else: `#!/bin/sh` then
  `cat /home/sandbox/.vault/github-push-token-<account>-<hash>/password`, saved at
  `~/.gitbin/askpass.sh` with mode 700.
- **The helper goes in the environment, never in the URL:**
  `GIT_ASKPASS=~/.gitbin/askpass.sh GIT_TERMINAL_PROMPT=0 git push origin <branch>`.
  `GIT_TERMINAL_PROMPT=0` is what turns a missing helper into a failure instead of a
  password prompt hanging in a non-interactive shell.
- **The remote stays a plain https URL.** No credential in a remote, no rewriting a
  remote to add one, and no `git remote add` for a repo that already exists.
- **A failing `git ls-remote` without the helper is the proof the token is not in the
  remote.** `could not read Username for 'https://github.com'` is the expected output,
  not a problem to fix by editing the remote.
- **After the push, three checks:** a byte scan of the working tree and of a fresh clone
  for token-shaped strings (`ghp_`, `github_pat_`, `x-access-token`, a `user:pass@` in a
  URL) returns 0; `git for-each-ref` shows no temporary ref; `.git/config` carries no
  credential. All three were 0 on every ref pushed tonight.

## 6. The four mistakes that cost the most time tonight

**A pinned CSP hash has to be recomputed in the same commit as the change to its
inline block.** Both pages pin their inline `<style>` and inline module with
sha256 hashes in the CSP meta. Editing either block without recomputing its pin
makes the page stop styling or stop running, and the failure looks like a broken
deploy rather than a stale hash. Compute the hash over the element's exact text
content, base64 the digest, and replace it in the same commit. Check the method
first by recomputing the pin that is already in the file and confirming it
matches, before you change anything.

**A pill's line count has to be read at every width, not at the width you have a
frame for.** stillwater's instruction pill was framed at 412, where it is one
line, and measured wrong at 320, 360 and 390, where it wrapped to two. The full
string needed 362px at 13px with .09em tracking, so it wrapped at every viewport
under 406. One frame is one width. Read the line count across the range, and if
the copy cannot fit at the type floor, shorten the copy rather than the type.

**An element positioned from a measured rect needs an event that fires when that
rect changes.** A one-shot call at load measures whatever the element happens to
be at that instant: a title that wraps a moment later, a safe-area inset that
arrives after layout, a font that swaps in. Re-read on resize and on any state
change that can move the anchor, and re-derive the offset from the element rather
than caching a number that happened to fit once. This cost a Godot page three
rounds tonight.

**Before creating a backup mirror, list the account's repos.** A full mirror of
`tiny-patiala` with about sixty branches already existed; a second repo one letter
off was created beside it and pushed to before anyone noticed. The same class of
mistake as reverting against a stale base: an action taken without the one command
that would have shown the truth. `GET /user/repos?per_page=100` costs one call and
answers it. An orphan mirror reads as a source with no mirror or a mirror with no
source in any audit that has not been told otherwise.

## 7. READ THE THING ITSELF, NOT THE REPORT OF IT

A rule with four instances, all from one night. Each number looked solid until
someone went to the artefact, and each was wrong.

- **The /45 label that was a placeholder.** The first district's target was read
  off the static markup. The script overwrites it on load with the district's own
  value, and the running page rendered /18. A static label is not the page's state.
- **The 13 of 18 that could not be reproduced.** In a spread where the same
  topology ranges 0 to 5, a single lucky run is evidence of nothing. It was
  withdrawn from the board rather than carried as a best-of.
- **The harness drawing lines it did not intend.** A drag captures every station
  its path passes within 34 px, so a slightly different sampling of the same
  intended line captures a different set. Runs now emit a digest of their input
  and are marked INVALID rather than counted. The guard was proven red before it
  was trusted: a deliberately wrong input came back INVALID.
- **The spawn that was unseeded.** The page draws passengers from a PRNG only for
  districts that carry a `ramp`; the first district does not, so it fell through
  to Math.random and the page's own randomness was as large as the difference
  being measured. Seeding Math.random at document start made two runs identical -
  without touching the page, because the published build must be the build that
  was measured.

The last one is the point of the rule: three of the four instances were
corrections, and one produced a capability. Going to the artefact is not only how
a fleet is audited; it is how one becomes measurable.

## 8. Reading a control back to the vault

The token lives in the vault file the askpass helper reads and nowhere else. After
a push, a byte scan of the working directories for the token should find zero
files outside the vault, and `git for-each-ref` should show no temporary refs.
Both were checked on the stillwater deploy: 0 and 0.

### Ancestry is not the same thing as a copy, and deleting a name is not deleting history

Three different things get called "backed up", and only one of them survives.

- **A commit that exists only in a working directory is not preserved.** The directory can
  be wiped between runs; tonight it was, twice. A commit becomes durable when it is pushed
  to a mirror and cloned back, which is also the only check that proves the mirror holds the
  bytes rather than a ref name pointing at them.
- **A mirror that carries the tip but not the history is a copy, not an ancestry.** If the
  clone is shallow or squashed, the tree hash can match while the lineage that explains the
  tree is gone. Clone the ref you pushed, and compare the tree hash *and* the commit hash
  before calling it safe.
- **Deleting a ref deletes a name, not the objects.** The objects stay until a gc collects
  them, and the reflog keeps the name reachable for a while, which is why a deleted branch is
  usually recoverable and why a force-push is the operation that actually loses things: it
  moves the only name off the commits it orphaned. Tonight's rule follows directly: no
  force-push, and before deleting any ref, push its tip to a mirror under a name you will
  remember, clone that mirror back, compare the tree hash, and only then delete. The
  deletion is then a decision about a name rather than a decision about history.

A commit is not preserved by being committed. Push it to a mirror and clone it
back before calling it safe: a local commit in a directory that can be wiped is a
commit that can be lost. `tiny-patiala-backup` did not exist until a class C branch
needed one, and was created for exactly this reason.
