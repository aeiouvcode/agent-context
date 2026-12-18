# md-structure: assert a document's shape, not just its syntax

A duplicated section is well-formed markdown. It parses, it renders, and it survives every check that only asks whether the file is valid. This catches it.

## Use

```
tools/md-structure/check_structure.py DOC [EXPECTED]
tools/md-structure/check_structure.py DOC --emit [EXPECTED]   # once, to record the current shape
```

`EXPECTED` defaults to `DOC` with `.md` replaced by `.headings.txt`. Exit 0 on pass, 1 on fail, so it drops straight into a build.

## What it asserts

1. every expected heading appears exactly once;
2. the headings appear in the expected order, compared as a list rather than a set;
3. no unexpected heading appears;
4. no paragraph over 200 characters is repeated verbatim - a doubled paragraph inside one section passes check 1 and still means the document says the same thing twice.

## Why it exists

On 2026-12-18 a bad edit to a generated board doubled two sections and took the file from 68 KB to 77 KB while the build reported success. Syntax was intact; the document was wrong. The board's build step now runs this check between rendering and publishing, and the check was proved to bite by appending a duplicate heading and confirming exit 1 before restoring the file.

The same shape recurs: a check validates a property adjacent to the one that matters. Syntax is not structure, and a successful build is not a correct document.

## Using it on a generated document

```sh
python3 render.py > "$DOC"
tools/md-structure/check_structure.py "$DOC" path/to/expected-headings.txt
```
