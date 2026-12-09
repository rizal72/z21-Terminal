# Vendor manuals

The vendor PDFs live in `docs/manuals/`, on the Mac only. The folder is ignored by git because the
repository is public and the manuals are copyrighted; what reached GitHub before the change stays in
its history. The search project reads the folder in place, read only, and the citations of its answers
come from the index, so a PDF is needed only to build or rebuild the index. Every manual added later
follows the same rule: download it into the folder, add a row here, never commit it.

The URLs below are the vendors' own download pages, not direct file links, because the direct links
carry hashes that change with each edition.

## The manuals

| File | Covers | Edition | Official download | Does not cover |
|---|---|---|---|---|
| `HM7000_Series_Decoders_Reference_Manual_V1.3.0_-_201123.pdf` | Hornby HM7000 series decoders: CV map, functions, programming | V1.3.0, 166 pages | https://uk.hornby.com/hm7000/hm-dcc-guides | The Hornby TXS only in part: the per-model function maps and sound projects are in separate function lists. Not the ESU LokPilot and LokSound, not the ZIMO MX630 |
| `SD510_-_Class_E645_E646_Function_List.pdf` | Function list of one Hornby sound project, class E645 and E646 | one page | https://uk.hornby.com/hm7000/hm-dcc-guides | Everything else: it refers back to the HM7000 manual for CVs and programming, and covers no other class |
| `z21-User-Manual-(DE, EN, FR).pdf` | The z21 command station: operation, connections, settings | edition 2025, 90 pages, German, English, French | https://www.z21.eu/en/downloads/manuals | Decoders, locomotives, the LAN protocol (see [Z21 LAN protocol](Z21_PROTOCOL.md)), the z21start and the black Z21 |
| `z21start-User-Manual-(DE, EN, FR).pdf` | The z21start | edition 12/2024, 88 pages, German, English, French | https://www.z21.eu/en/downloads/manuals | The z21 and the black Z21 |
| `z21black-manual-italian-spanish-portuguese-.pdf` | The black Z21, in Italian, Spanish and Portuguese | edition not printed in the file, 88 pages | https://www.z21.eu/en/downloads/manuals | The other languages of the same manual, and the other models |

## Decisions and dead ends

- **The manuals stay out of git.** Tracking them "for now" was rejected: it keeps copyrighted files on a
  public repository, and nothing but the Mac reads them. The PC loses them at the next pull, and no
  code on the PC reads a manual.
- **Manuals follow the decoders in use, not the other way round.** The roster in the stored
  configuration says which decoders exist; a manual is added when a decoder has none here.
