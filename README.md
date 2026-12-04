# What Google read the Spanish back as

This branch is a record, kept by the job "Read the Spanish back" in the main branch's `.github/workflows/read-back.yml`.

- `es-en.json` holds each Spanish text the job has sent to Google's Cloud Translation, the English Google gave for it, and the day it was asked. A text is sent once and its reading is never changed.
- `status.json` says how the last run ended: how many texts it sent, and, when it failed, why.

Nothing else belongs here, and nothing here is published. The main branch's `sazips/readback.py` reads and writes it, and `docs/spec.md` has why, under "Reading the Spanish back".
