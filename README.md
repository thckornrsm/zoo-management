# CHANGAN Zoo Management

## 1. Project Overview

`changan_zoo` is a custom Odoo 17 Community app based on the CHANGAN Zoo assignment. It centralizes animal and resource records so zookeepers can enter and find information with less duplicate work.

- Track animals by name, category, species, age, photo, and living zone. Transfer an animal by changing its zone.
- Manage living zones with assigned zookeepers, a team lead, and related animal records.
- Maintain zookeeper profiles with a position, age, photo, monthly salary, and optional responsibilities.
- Reuse categories, species, positions, and responsibilities. Open related records through smart buttons and follow changes in Chatter.

See the [original requirements](docs/REQUIREMENTS.md).

## 2. Technology Stack

| Component | Project setup |
| --- | --- |
| Application | Odoo 17 Community, branch `17.0`. The module depends on `base`, `mail`, and `web`. |
| Python | Python 3.11 with Odoo ORM. The Windows scripts expect `.venv311`. |
| Database | PostgreSQL. The Windows development environment uses PostgreSQL 16. |
| Interface | Odoo XML views and menus, with JavaScript and CSS for backend UI enhancements. |
| Local environment | Windows and PowerShell, with optional batch helpers. |

## 3. Repository and Folder Structure

```text
workspace/
├── odoo/                       # Official Odoo Community checkout, branch 17.0
│   ├── odoo/                   # Odoo framework and internal addons in odoo/addons/
│   ├── addons/                 # Standard Community addons, including mail and web
│   ├── odoo-bin
│   ├── requirements.txt
│   ├── .venv311/                # Created locally
│   └── odoo.conf                # Created locally
├── zoo-management/             # This repository
│   ├── changan_zoo/            # Custom addon, including its demo data and tests
│   ├── scripts/                # Odoo startup, CSV import, and tunnel helpers
│   ├── docs/
│   ├── odoo.conf.example
│   └── README.md
└── web/                        # Optional separate checkout
    └── web_responsive/
```

Odoo core stays in the [official Odoo repository on branch `17.0`](https://github.com/odoo/odoo/tree/17.0) so the custom module and upstream Odoo can be maintained independently. Odoo scans the parent directories in `addons_path` for module manifests. Add the `zoo-management` directory so Odoo can find `changan_zoo/__manifest__.py`. `web_responsive` is optional and the baseline setup omits it.

## 4. Prerequisites and Installation

Install [Git](https://git-scm.com/download/win), [Python 3.11](https://www.python.org/downloads/windows/) with pip and the Python launcher, and [PostgreSQL 16](https://www.postgresql.org/download/windows/) with its command-line tools. For dependency builds on Windows, install Visual Studio Build Tools with the C++ workload. See [Odoo's source installation guide](https://www.odoo.com/documentation/17.0/administration/on_premise/source.html).

### Clone and install dependencies

Open PowerShell in any folder where you want the two repositories. If GitHub prompts you to sign in, use an account with access to `zoo-management`. Run the remaining project commands from `zoo-management` unless noted.

```powershell
git clone --branch 17.0 --single-branch https://github.com/odoo/odoo.git odoo
git clone https://github.com/thckornrsm/zoo-management.git zoo-management
Set-Location .\zoo-management

py -3.11 -m venv ..\odoo\.venv311
& ..\odoo\.venv311\Scripts\Activate.ps1
python -m pip install -r ..\odoo\requirements.txt
```

If PowerShell blocks `Activate.ps1`, install the dependencies with `..\odoo\.venv311\Scripts\python.exe -m pip install -r ..\odoo\requirements.txt`.

### Create the PostgreSQL role

Start the PostgreSQL service. Run `psql` as the PostgreSQL administrator, then use the SQL prompt to create a separate login for Odoo. If `psql` is missing from `PATH`, use its full path from your PostgreSQL `bin` directory.

```powershell
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres
```

```sql
CREATE ROLE odoo_zoo WITH LOGIN CREATEDB NOSUPERUSER NOCREATEROLE;
\password odoo_zoo
\q
```

The password prompt sets the password for `odoo_zoo`. `CREATEDB` lets Odoo create the local database during setup.

## 5. Odoo Configuration

Copy [the example configuration](odoo.conf.example) to the sibling Odoo checkout and edit it. If you already have `odoo.conf`, merge the settings you need into that file.

```powershell
if (-not (Test-Path ..\odoo\odoo.conf)) {
    Copy-Item .\odoo.conf.example ..\odoo\odoo.conf
}
notepad ..\odoo\odoo.conf
```

- `admin_passwd` is the Odoo Database Manager master password. Choose a unique value. The Odoo administrator's sign-in password is set separately when you create the database.
- `db_user` and `db_password` are the PostgreSQL login and password. Adjust `db_host` and `db_port` if your PostgreSQL server uses a different address or port.
- `addons_path` includes `../odoo/addons` for the standard Community addons and `.` for the custom repository. Odoo also loads its internal `odoo/odoo/addons` directory. These relative paths assume you launch commands from `zoo-management`. Use absolute paths if you launch Odoo from another working directory.
- `http_interface = 127.0.0.1` keeps this setup local. The project scripts and example use `http_port = 8069`.

> หมายเหตุ ตัวอย่างนี้ใช้พาธเทียบจากโฟลเดอร์ `zoo-management` จึงย้ายทั้งสอง repo ไปไว้ในโฟลเดอร์อื่นได้โดยคงโครงสร้างเดิม

## 6. Running and Upgrading the Application

### Create the database and install

1. Start standard Odoo locally for initial setup. `run-odoo.bat` blocks Database Manager routes, so use `odoo-bin` for this step.

   ```powershell
   ..\odoo\.venv311\Scripts\python.exe -B ..\odoo\odoo-bin -c ..\odoo\odoo.conf
   ```

2. Open `http://localhost:8069/web/database/manager`. Create a database named `zoo_db`, using the master password from `odoo.conf`. Set the Odoo administrator's email and password. Select **Demo Data** here if you want the fictional sample records.
3. In Odoo, enable developer mode under **Settings**, then go to **Apps → Update Apps List**. Search for **Zoo Management** and click **Activate**. You can also stop Odoo and install on an initialized `zoo_db` from PowerShell.

   ```powershell
   ..\odoo\.venv311\Scripts\python.exe -B ..\odoo\odoo-bin -c ..\odoo\odoo.conf -d zoo_db -i changan_zoo --stop-after-init
   ```

4. In **Settings → Users & Companies → Users**, open the intended internal account. Under **Access Rights**, set **Zoo Management → User** and save. The role can manage all Zoo records and view zookeeper salaries. See [access control](docs/SECURITY.md).
5. Stop the setup server with `Ctrl+C` if it is still running. For normal use, start the project server and sign in at `http://localhost:8069`.

   ```powershell
   .\run-odoo.bat
   ```

### Upgrade an existing database

After pulling module changes, back up the database and filestore. Stop any tunnel and the running Odoo server before applying the upgrade.

```powershell
..\odoo\.venv311\Scripts\python.exe -B ..\odoo\odoo-bin -c ..\odoo\odoo.conf -d zoo_db -u changan_zoo --stop-after-init
```

After it succeeds, run `.\run-odoo.bat`. The existing `.\upgrade-zoo.bat` is an alternative that upgrades `zoo_db` and leaves the standard Odoo server running. Stop that server and switch back to `.\run-odoo.bat` before opening a review tunnel.

## 7. Sample Data

- **Built-in demo.** Select **Demo Data** when creating `zoo_db`, then install Zoo Management. Odoo loads 8 animals, 3 living zones, 3 zookeepers, 8 species, and 3 positions from the demo XML. Every installation also loads 6 starter categories and 9 starter responsibilities. Assign responsibilities to a demo zookeeper to try the workflow. [Demo records](changan_zoo/demo/zoo_demo.xml) · [Categories](changan_zoo/data/zoo_animal_category_data.xml) · [Responsibilities](changan_zoo/data/zoo_responsibility_data.xml)
- **Optional UAT CSV import.** If you have the separate `01_zookeepers.csv`, `02_living_zones.csv`, and `03_animals.csv` files, place them in your Downloads folder or set `ZOO_IMPORT_SOURCE` to their directory. Use a separate database with Zoo Management installed, demo data off, and the THB currency active. The script validates the dataset and rolls back by default. [CSV import script](scripts/import_test_data.py)

```powershell
$env:ZOO_IMPORT_DATABASE = 'zoo_csv_demo'
$env:ZOO_IMPORT_COMMIT = '0'
Get-Content -Raw .\scripts\import_test_data.py |
    & ..\odoo\.venv311\Scripts\python.exe -B ..\odoo\odoo-bin shell -c ..\odoo\odoo.conf -d $env:ZOO_IMPORT_DATABASE
```

Use the actual name of your separate database. After a successful validation, set `ZOO_IMPORT_COMMIT` to `1` and rerun only if you want to save the import. A clone contains the module source and bundled demo XML. The development PostgreSQL database and filestore are stored separately.

## 8. Application Usage

1. Under **Zoo Management → Configuration**, review **Animal Categories** and create **Species** under the correct category. Configure **Positions** and **Responsibilities**.
2. Under **Zookeepers**, create profiles and assign each person a position and any responsibilities.
3. Under **Living Zones**, create a zone, add the **Assigned Zookeepers**, and select a **Lead Zookeeper** from the team.
4. Under **Animals**, choose a category, compatible species, and living zone. To transfer an animal, change its **Living Zone**. Its lead and team follow the new zone. From a zone, **Add Animal** opens a form with that zone preselected.
5. Use **Animals** and **Zookeepers** on a zone, or **Living Zones** and **Animals** on a zookeeper profile, to open related records.

## 9. External Demo Access (Optional)

Cloudflare Quick Tunnel is optional. For an external review, apply the configuration, backup, and account setup in the [Windows deployment guide](docs/DEPLOYMENT.md). Run `.\run-odoo.bat`, then run `.\start-tunnel.bat` in a second terminal. Verify the generated HTTPS `/web/login` URL before sharing it. Give reviewers their login details privately.

Keep the host computer and Odoo running during the review. Quick Tunnel URLs may change when the tunnel restarts. Run `.\stop-tunnel.bat` to close public access while Odoo continues running locally.

## 10. Testing and Technical Documentation

Run the existing Odoo tests from the repository root on a fresh disposable database. Choose a name that is unused and an available HTTP port.

```powershell
..\odoo\.venv311\Scripts\python.exe -B ..\odoo\odoo-bin -c ..\odoo\odoo.conf -d zoo_test_fresh -i changan_zoo --test-enable --test-tags /changan_zoo --stop-after-init --http-port=8075
```

- [Test commands, upgrade tests, and manual acceptance checks](docs/TEST_CASES.md)
- [Technical design and data relationships](docs/TECHNICAL_DESIGN.md)
- [Access controls](docs/SECURITY.md)
- [External review deployment and troubleshooting](docs/DEPLOYMENT.md)

## 11. Security and Git Repository Hygiene

Keep local `odoo.conf` files, environment files with secrets, database dumps, filestores, virtual environments, Python caches, logs, and Cloudflare credentials outside version control. See [`.gitignore`](.gitignore) for common local paths. Keep checkout-specific configuration and Odoo's standard source in the sibling `odoo` directory. Use the placeholder-only configuration example when sharing setup instructions.
