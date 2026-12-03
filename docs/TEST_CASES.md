# Zoo Management verification

## Run the tests

Run the test suite on a new, disposable Odoo 17 database. Choose an unused database name.

```powershell
..\odoo\.venv311\Scripts\python.exe -B ..\odoo\odoo-bin -c ..\odoo\odoo.conf -d zoo_resources_fresh_test -i changan_zoo --test-enable --test-tags /changan_zoo --stop-after-init --http-port=8075
```

Version 17.0.1.2.0 passed **37 tests with zero failures or errors** on a fresh install. The fresh installation used Odoo Community with the module's optional demo data.

| ID | Check | Result |
| --- | --- | --- |
| RES-01 | Create positions and duties. Try whitespace-only and duplicate names. | Passed. Both models reject blank names and case-insensitive duplicates. |
| RES-02 | Assign duties and try to delete referenced positions, duties, or zookeepers. | Passed. Multiple duties are supported and referenced records are protected. |
| RES-03 | Add and remove team members and change leads through ORM and Form. | Passed. Teams may span several zones. Invalid teams and lead selections are rejected. A lead change keeps other members. |
| RES-04 | Create and transfer animals. Compare smart-button lists and counts. | Passed. Lead, team, and counts follow the zone and its team changes. |
| RES-05 | Create from Add Animal using the Odoo Form helper and Chrome. | Passed. The zone is locked, and saving refreshes the originating list and count. The team list is filtered and excludes salary. |
| REG-01 | Run animal, zone, zookeeper, and category/species regressions. | Passed. Category filtering and incompatible category/species rejection remain covered. |
| SEC-01 | Verify access to all seven models and menu visibility. | Passed. Zoo Users have CRUD and can read salary. Other accounts lack application access. |
| IMP-01 | Dry-run the original UAT CSVs and replay them. | Passed. The initial run prepared 31 records. Replay created zero duplicates and preserved extra team and duty data. |

## Manual acceptance

1. On a test database, grant **Zoo Management → User** to an authorized internal account. Verify that the account can open all four Configuration entries and view salary on a zookeeper profile. Use another internal account to verify that the Zoo menus are hidden.
2. Create a position and a responsibility in **Configuration**. On a zookeeper profile, select the position and multiple responsibilities. Confirm its living zones appear in the read-only section.
3. On a living zone, add at least two assigned zookeepers. Select a lead from the team. Change the lead, then confirm the previous lead stays assigned. Try removing the new lead and confirm the form requires a replacement.
4. Click **Add Animal**. Verify the zone is prefilled and read-only. Enter the animal details and save. Confirm the animal appears in the zone list and the counts increase for its team members.
5. Open the **Zookeepers** smart button and check that only the current team appears with names, positions, and responsibilities. Transfer the animal to another zone and confirm its lead, team, and the affected counts update.
