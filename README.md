# palat-veto

CS2 Veto Predictor (single-file app, v4.4). `main` = production, `test` = preview builds.

Checks before every push: `sh tests/run.sh` (all upstream answers are faked). Hosted on Cloudflare Workers, deployed from `main`.
