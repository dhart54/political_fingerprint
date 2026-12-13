# Amendment detail in expanded receipts

The checked projection in frontend/lib/amendmentStages.mjs carries the
recorded Committee of the Whole decision for eight questions and the
Record wording for six offers. The disclosure quotes the frozen offer
passage after the Clerk's introduction, with whitespace as preserved by
the eight-question verifier. Each quote must hash to both the offered
and printed bodies. Rolls 250 and 252 retain the spacing holds and ship
no text. A Record link opens the containing item. The page printed on
the link identifies the passage within that item.

The match requires the exact House question, date, measure and Clerk
source within a consistent profile context. A conflicting recorded result
withholds that decision. The parent bill's status cannot fill either field.
The report number identifies the printed amendment within the report.
No formal amendment identifier or sponsor is inferred. All eight remain
held for formal identity. The original queue and role inventories stand.

From the repository root with frontend dependencies installed, run

```sh
sh checkpoints/eight/replay.sh
node --test frontend/tests/amendment-stage.test.mjs frontend/tests/verified-role.test.mjs
export CHROMIUM_PATH=/usr/bin/chromium
(cd frontend && node tests/role-phone.cjs)
sh checkpoints/role-card/journey.sh
```

The first command checks the frozen index and receipts. Keep checkpoints/hr1
and checkpoints/record-questions alongside checkpoints/eight. The Node test
pins both input digests and compares the whole projection. The isolated
360px route uses synthetic rows with no positions and intercepts all external
navigation. It tests exact popup destinations without checking live availability
or measuring the frequency of compatible API rows.
