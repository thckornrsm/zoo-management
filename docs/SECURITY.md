# Zoo Management access control

Enable **Zoo Management → User** on the Odoo user's **Access Rights** tab. Grant it only to personnel authorized to manage all zoo records and view monthly salaries. The group implies internal-user access and is assigned explicitly.

| Account | Zoo records and menus |
| --- | --- |
| Zoo User | Create, read, update, and delete on all seven models, subject to validation and reference constraints |
| Internal user without Zoo User, portal user, or public visitor | No application access |
| Odoo superuser | Standard Odoo superuser behavior |

The current application uses `changan_zoo.group_zoo_user_full`. The team on a living zone describes operational responsibility. It carries no access grants. Keeper profiles are independent business records.
