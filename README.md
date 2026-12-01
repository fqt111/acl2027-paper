# acl2027-paper

Paper repository for ACL 2027, written with the official ACL style files.

## Contents

- `main.tex` — paper source (official ACL LaTeX template)
- `acl.sty` — official ACL style file (`[review]` mode: anonymous + line numbers; remove the option for camera-ready)
- `acl_natbib.bst` — official bibliography style
- `custom.bib` — bibliography entries

## Build

```bash
latexmk -pdf main.tex
```

Based on the official template: https://github.com/acl-org/acl-style-files

ACL 2027: 65th Annual Meeting of the Association for Computational Linguistics, Kyoto, Japan, August 2027. Papers are submitted via ACL Rolling Review (ARR).