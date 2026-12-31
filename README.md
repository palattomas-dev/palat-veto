# palat-veto

CS2 Veto Predictor (single-file app, v4.6.1). `main` = production, `test` = preview builds.

Checks before every push: `sh tests/run.sh` (all upstream answers are faked). Hosted on Cloudflare Workers, deployed from `main`.


History storage: the newest 100-199 records are plain JSON in localStorage `vetoHistory`, older ones are packed in blocks of 100 (`vetoHistory_z0`, `_z1`, ...). Read with `histGet()` and write with `histPut()` only. Packing uses [lz-string](https://github.com/pieroxy/lz-string) (MIT, (c) 2013 Pieroxy).
