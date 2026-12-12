# Keep benchmark inputs and local references outside version control

No tracked caches, builds, environments or package metadata were found. The two original build prompts differ by SHA-256, so both versions and the PDFs are preserved locally in docs/reference. Removed source and derived BENCH files from the index because the checkout supplies no redistribution license. Existing history still contains them. Added a checksum-verified setup command. Updated the empty API response assertion for the existing synthetic field.

Local output using the existing .test-deps pytest installation

```
python -m sentinel.prepare
Verified local benchmark and synthetic fixture checksums.
python -m pytest -q --tb=short
105 passed in 13.97s
```
