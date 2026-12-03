# External review on Windows

Cloudflare Quick Tunnel publishes the existing Odoo 17 Community server on `http://127.0.0.1:8069`. Reviewers sign in to `zoo_db` with a dedicated reviewer account. The **Zoo Management → User** role grants access to all Zoo records, including salaries, and permits creating, editing, and deleting records within the app's existing rules. Review edits are live.

## Before opening access

1. Confirm the installed `changan_zoo` version in Odoo Apps matches `changan_zoo/__manifest__.py`. Use the existing Windows startup script and its sibling Odoo checkout and Python environment.
2. Back up `zoo_db` with PostgreSQL 16 `pg_dump --format=custom` and archive the `filestore\zoo_db` directory from Odoo's `data_dir` together. Take both against a consistent database snapshot or pause writes while copying them. Store backups under `%LOCALAPPDATA%\ChanganZooReview\backups` outside the repository. Verify the dump with `pg_restore --list` and `pg_restore --file=NUL`. Test the filestore ZIP and check that every referenced attachment is present and matches its checksum.
3. In Odoo, set **Customer Account** to **On invitation**. The dedicated reviewer is an Internal User with **Zoo Management → User** and no **Access Rights** or **Settings** administration groups. Use a strong unique password. If you store a copy using Windows DPAPI, the example below expects it at `%LOCALAPPDATA%\ChanganZooReview\reviewer-password.dpapi`. Keep the password, Odoo configuration, backups, and tunnel state outside Git.
4. Install the official [Windows cloudflared executable](https://developers.cloudflare.com/tunnel/downloads/) and make it available on `PATH` or at `%LOCALAPPDATA%\ChanganZooReview\cloudflared.exe`. If setting up on another PC, create `%LOCALAPPDATA%\ChanganZooReview` under the Windows account that starts and stops the tunnel. Restrict access to that account and `SYSTEM` before storing any credentials or backups there.

Keep the existing PostgreSQL, addons, and data directory settings in `..\odoo\odoo.conf`. Under `[options]`, apply these six Odoo settings and restart Odoo with `run-odoo.bat`.

```ini
http_interface = 127.0.0.1
http_port = 8069
db_name = zoo_db
dbfilter = ^zoo_db$
list_db = False
proxy_mode = True
```

`run-odoo.bat` loads the repository's HTTP entry point, which returns 404 for `/web/database` and the legacy XML-RPC and JSON-RPC endpoints. Odoo's browser API remains available and enforces the signed-in user's permissions. The tunnel forwards HTTP traffic to port 8069 only. PostgreSQL remains outside the tunnel. See [Odoo's deployment guide](https://www.odoo.com/documentation/17.0/administration/install/deploy.html).

## Start and share

From the repository, start Odoo in one terminal. If it already runs with the settings above and the current startup script, reuse it.

```powershell
.\run-odoo.bat
```

In a second terminal, start the tunnel once public access has been approved.

```powershell
.\start-tunnel.bat
```

The script checks the local login and Database Manager restrictions and prints a temporary HTTPS URL. Before sharing its `/web/login` page, sign in from the public URL, check the Zoo menus and an existing image, and confirm in a separate private window that the Database Manager returns 404 and protected Zoo records require authentication. Deliver the dedicated reviewer's sign-in details privately.

If you already have the DPAPI file, run the following in a local PowerShell window under the same Windows account that encrypted it. Paste the copied password into an approved password-sharing tool and clear the clipboard afterward with `Set-Clipboard -Value ''`.

```powershell
$reviewPasswordPath = Join-Path $env:LOCALAPPDATA 'ChanganZooReview\reviewer-password.dpapi'
$reviewPassword = Get-Content -LiteralPath $reviewPasswordPath | ConvertTo-SecureString
Set-Clipboard -Value ([System.Net.NetworkCredential]::new('', $reviewPassword).Password)
```

## Stop

```powershell
.\stop-tunnel.bat
```

The stop script checks the saved PID, executable, and start time before stopping the tunnel it launched. Odoo stays available locally. Close the tunnel before upgrades or maintenance. To stop Odoo too, press `Ctrl+C` in its startup terminal. When the reviewer no longer needs access, archive the reviewer user or rotate its password through Odoo Settings.

## Troubleshooting and limitations

- If startup reports that login or the route checks failed, restart Odoo with `run-odoo.bat` and test `http://127.0.0.1:8069/web/login` first. The Cloudflare log is `%LOCALAPPDATA%\ChanganZooReview\tunnel.log`.
- HTTP 502 from Cloudflare usually means it cannot reach the local Odoo process. Check port 8069 and the Odoo startup output. If Cloudflare cannot connect, check outbound connectivity and whether an existing `%USERPROFILE%\.cloudflared\config.yml` conflicts with Quick Tunnel. Leave existing named-tunnel configuration intact while investigating.
- If Cloudflare returns `429` while provisioning the tunnel, no public URL was assigned. Keep Odoo running locally and wait before retrying `start-tunnel.bat`. Check `%LOCALAPPDATA%\ChanganZooReview\tunnel.log` for the provisioning error. If the new URL fails to resolve immediately, allow DNS to propagate before testing again.
- Each start can generate a different URL. Public access ends when the tunnel stops or the host goes offline. Odoo login is the access gate for anyone who has the URL. Quick Tunnels are intended for temporary testing, have no uptime guarantee, allow up to 200 in-flight requests, and do not support Server-Sent Events. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
