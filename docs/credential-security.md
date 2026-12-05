# Credential safety

Google service-account private keys must never be stored in Git, even in a private repository. Keep Google Play submission credentials in EAS remote credential storage or outside the checkout. Never copy a replacement key into tracked files.

Run `python scripts/install_credential_hooks.py` after cloning. The pre-commit hook inspects staged content, including renamed JSON files. The pre-push hook scans the full ancestry of every branch being pushed, including keys deleted in later commits. Run `python scripts/check_credentials.py --all-history` to audit reachable history. Checks print filenames, never credential contents. Python 3 is required; checks fail closed if inspection fails.

GitHub secret scanning and push protection are enabled. Do not bypass a credential warning. CI also scans history; a CI failure is detection after a push and is not a substitute for push protection.

## December 2026 history cleanup

All eight public branches were rewritten to remove the exposed service-account file and its private-key blob. Commit hashes changed. Do not merge or push an old clone's history back into the cleaned repository. Preserve uncommitted changes privately, clone the cleaned repository, then reapply only reviewed non-secret changes. Do not copy old `.git` folders, credentials, or restore bundles into the new clone.

Old pull-request references, forks, cached commits and other people's clones can retain copies. These require separate cleanup or GitHub Support. Repository cleanup does not revoke a Google credential. Revoke the exposed key and replace the EAS Google Play credential when Google permits access; do not claim revocation is complete until verified.
