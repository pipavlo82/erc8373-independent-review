# Reproduction instructions

This directory is an additive local publication candidate. All commands below are read-only after extraction.

1. Run python -I -B verify.py in this directory. The verifier checks JSON syntax, LF-only text, forbidden private-path or credential patterns, the frozen source and license hashes, and exact package membership.

2. The preparation workspace contains input_record.py. Run it there to verify the supplied sanitized corrected input ZIP, its CRC, its internal manifest and the pinned public source trees. The actual input SHA-256 is 36cc3fb8769cefcce1a0ab70ac25da12501ba085daee43a1f9bb32315640d211.

3. Run project_input.py from the preparation workspace to rebuild the selected public projection. It refuses a changed input, source tree or existing differing file. It performs no network calls and no native test campaign.

4. Run python -I -B verify.py after extracting the publication archive. The archive has no nested archive or compiled artifact.

The historical native runners and private source are intentionally unavailable in this delivery. Successful verification establishes package integrity and record consistency only.
