#!/usr/bin/env python3
"""Assert the structure of a markdown document, not just its syntax.

Syntax is not structure. A duplicated section is well-formed markdown and survives
every check that only asks whether the file parses, so this asserts shape instead:
every expected heading exactly once, in order, nothing unexpected, and no long
paragraph repeated verbatim.

Usage:
  check_structure.py DOC [EXPECTED]
  check_structure.py DOC --emit [EXPECTED]     # write the current headings as the expectation

EXPECTED defaults to DOC with '.md' replaced by '.headings.txt'. Exit 0 on pass, 1 on fail.
"""
import sys, os, collections

def headings(doc):
    return [l[3:].strip() for l in doc.split('\n') if l.startswith('## ')]

def main(argv):
    if len(argv) < 2:
        print(__doc__); return 2
    doc_path = argv[1]
    emit = '--emit' in argv
    rest = [a for a in argv[1:] if not a.startswith('--')]
    exp_path = rest[1] if len(rest) > 1 else os.path.splitext(doc_path)[0] + '.headings.txt'
    doc = open(doc_path).read()
    found = headings(doc)
    if emit:
        open(exp_path, 'w').write('\n'.join(found) + '\n')
        print('wrote %d headings to %s' % (len(found), exp_path))
        return 0
    if not os.path.exists(exp_path):
        print('STRUCTURE FAIL: no expectation file at %s - run with --emit once to create it' % exp_path)
        return 1
    expected = [l.rstrip('\n') for l in open(exp_path) if l.strip()]
    errors = []
    counts = collections.Counter(found)
    for h in expected:
        c = counts.get(h, 0)
        if c == 0: errors.append('MISSING heading: %r' % h)
        elif c > 1: errors.append('DUPLICATED heading (%d times): %r' % (c, h))
    for h in counts:
        if h not in expected: errors.append('UNEXPECTED heading: %r' % h)
    if not errors and found != expected:
        errors.append('ORDER differs from expectation\n  found:    %s\n  expected: %s' % (found, expected))
    paras = collections.Counter(p.strip() for p in doc.split('\n\n') if len(p.strip()) > 200)
    for p, c in paras.items():
        if c > 1: errors.append('REPEATED paragraph (%d times): %r' % (c, p[:80]))
    if errors:
        print('STRUCTURE FAIL (%s)' % doc_path)
        for e in errors: print(' -', e)
        return 1
    print('STRUCTURE OK (%s): %d sections, each exactly once, in order; no repeated paragraph' % (doc_path, len(found)))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
