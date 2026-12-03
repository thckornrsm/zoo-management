"""Import the fictional Zoo UAT dataset from within Odoo 17 Shell.

Pipe this file into Odoo Shell for zoo_db. It looks in the repository's
test_data directory or Downloads. Set ZOO_IMPORT_SOURCE to use another
directory. The existing Species column resolves to a Category and Species.
By default the script validates and rolls back. Set ZOO_IMPORT_COMMIT=1 to
commit after validation. To use a test database, explicitly set
ZOO_IMPORT_DATABASE to its name.
"""

import csv
import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from odoo import Command


# Category of each species name used by the UAT CSV files.
_CATEGORY_SPECIES = {
    "mammals": (
        "African Elephant", "African Lion", "Brown Bear", "Deer", "Giant Panda",
        "Giraffe", "Lion", "Monkey", "Otter", "Plains Zebra", "Seal", "Zebra",
    ),
    "birds": (
        "Cockatoo", "Keel-billed Toucan", "Macaw", "Parrot", "Penguin", "Scarlet Macaw", "Toucan",
    ),
    "reptiles": (
        "African Spurred Tortoise", "Bearded Dragon", "Corn Snake",
        "Crocodile", "Iguana", "Python", "Tortoise",
    ),
}
_CATEGORY_BY_SPECIES = {
    name.casefold(): f"changan_zoo.category_{category}"
    for category, names in _CATEGORY_SPECIES.items()
    for name in names
}


def configured_species(env):
    return {
        (species.category_id.id, species.name.strip().casefold()): species
        for species in env["zoo.species"].search_fetch([], ["name", "category_id"])
    }


def resolve_species(env, name, known_species):
    """Reuse a species in its mapped category, creating it from the CSV name if needed."""
    xmlid = _CATEGORY_BY_SPECIES.get((name or "").strip().casefold())
    if xmlid is None:
        raise ValueError(f"No animal category mapping for species {name!r}.")
    category = env.ref(xmlid)
    key = (category.id, name.strip().casefold())
    if key not in known_species:
        known_species[key] = env["zoo.species"].create({
            "name": name.strip(), "category_id": category.id,
        })
    return known_species[key]


MODULE = "__import__"
DATASETS = (
    ("01_zookeepers.csv", "zoo.zookeeper", {
        "Name": "name", "Position": "position", "Age": "age",
        "Monthly Salary": "monthly_salary", "Currency": "currency_id",
    }),
    ("02_living_zones.csv", "zoo.living.zone", {
        "Name": "name", "Responsible Zookeeper/External ID": "zookeeper_id",
    }),
    ("03_animals.csv", "zoo.animal", {
        "Name": "name", "Species": "species", "Age": "age",
        "Living Zone/External ID": "zone_id",
    }),
)
EXPECTED_COUNTS = {"zoo.zookeeper": 5, "zoo.living.zone": 6, "zoo.animal": 20}
EXPECTED_ZONE_COUNTS = {
    "Safari Zone": 5,
    "Reptile Zone": 4,
    "Tropical Bird Zone": 4,
    "Aquatic Zone": 3,
    "Forest Zone": 3,
    "Animal Nursery": 1,
}
EXPECTED_LEAD_COUNTS = {
    "James Wilson": (2, 6),
    "Sarah Miller": (1, 4),
    "Daniel Brown": (1, 4),
    "Emily Davis": (1, 3),
    "Michael Lee": (1, 3),
}
RELATION_MODELS = {"zookeeper_id": "zoo.zookeeper", "zone_id": "zoo.living.zone"}


def source_directory():
    configured = os.environ.get("ZOO_IMPORT_SOURCE")
    if configured:
        return Path(configured).expanduser()
    local = Path("test_data")
    if all((local / filename).is_file() for filename, _, _ in DATASETS):
        return local
    return Path.home() / "Downloads"


def read_sources(directory):
    datasets = {}
    seen_ids = set()
    for filename, model, columns in DATASETS:
        rows = {}
        with (directory / filename).open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            headings = ["External ID", *columns]
            if sorted(reader.fieldnames or []) != sorted(headings):
                raise ValueError(f"{filename}: expected the columns {headings}.")
            for row in reader:
                if None in row or any(not value or not value.strip() for value in row.values()):
                    raise ValueError(f"{filename}:{reader.line_num}: incomplete or extra values.")
                xml_id = row["External ID"].strip()
                if not re.fullmatch(r"__import__\.zoo_uat_[a-z0-9_]+", xml_id):
                    raise ValueError(f"{filename}:{reader.line_num}: invalid External ID.")
                if xml_id in seen_ids:
                    raise ValueError(f"{filename}:{reader.line_num}: duplicate External ID {xml_id}.")
                seen_ids.add(xml_id)
                rows[xml_id] = {field: row[header].strip() for header, field in columns.items()}
        if len(rows) != EXPECTED_COUNTS[model]:
            raise ValueError(f"{filename}: expected {EXPECTED_COUNTS[model]} rows, got {len(rows)}.")
        datasets[model] = rows
    return datasets


def prepare_values(env, xml_id, source_values, bound_records, currency, species_by_key, positions):
    values = source_values.copy()
    for field, expected_model in RELATION_MODELS.items():
        if field in values:
            target_id = values[field]
            related = bound_records.get(target_id)
            if related is None or related._name != expected_model:
                raise ValueError(f"{xml_id}: {field} references an unknown {expected_model}: {target_id}.")
            values[field] = related.id
    if "age" in values:
        values["age"] = int(values["age"])
        if values["age"] < 0:
            raise ValueError(f"{xml_id}: age must be zero or greater.")
    if "monthly_salary" in values:
        if values["currency_id"] != "THB":
            raise ValueError(f"{xml_id}: the salary currency must be THB.")
        try:
            amount = Decimal(values["monthly_salary"])
        except InvalidOperation as error:
            raise ValueError(f"{xml_id}: invalid monthly salary.") from error
        if not amount.is_finite() or amount < 0:
            raise ValueError(f"{xml_id}: invalid monthly salary.")
        values["monthly_salary"] = float(amount)
        values["currency_id"] = currency.id
    if "position" in values:
        title = values.pop("position")
        key = title.lower()
        if key not in positions:
            positions[key] = env["zoo.position"].create({"name": title})
        values["position_id"] = positions[key].id
    if "species" in values:
        species = resolve_species(env, values.pop("species"), species_by_key)
        values.update(category_id=species.category_id.id, species_id=species.id)
    return values


def check_values(xml_id, record, values):
    actual = record.read(list(values), load=None)[0]
    differences = [field for field, expected in values.items() if actual[field] != expected]
    if differences:
        fields = ", ".join(differences)
        raise ValueError(f"{xml_id}: data differs from the CSV in {fields}. Existing data is preserved.")


def import_records(env, datasets, currency):
    xml_model = env["ir.model.data"]
    bound = {}
    expected = {}
    created_counts = {}
    species_by_key = configured_species(env)
    positions = {p.name.strip().lower(): p for p in env["zoo.position"].search([])}
    for model, rows in datasets.items():
        model_records = env[model].with_context(tracking_disable=True)
        names = [xml_id.split(".", 1)[1] for xml_id in rows]
        references = xml_model.search([("module", "=", MODULE), ("name", "in", names)])
        existing_ids = set()
        for reference in references:
            xml_id = f"{MODULE}.{reference.name}"
            if reference.model != model:
                raise ValueError(f"{xml_id}: already points to {reference.model}, expected {model}.")
            record = model_records.browse(reference.res_id).exists()
            if not record or record.id in existing_ids:
                raise ValueError(f"{xml_id}: missing record or duplicate record binding.")
            bound[xml_id] = record
            existing_ids.add(record.id)
        unbound = model_records.search_count([("id", "not in", list(existing_ids))])
        if unbound:
            raise ValueError(f"{model}: {unbound} existing records lack a matching dataset External ID.")

        missing = []
        for xml_id, source_values in rows.items():
            values = prepare_values(
                env, xml_id, source_values, bound, currency, species_by_key, positions,
            )
            expected[xml_id] = values
            if xml_id in bound:
                check_values(xml_id, bound[xml_id], values)
            else:
                missing.append(xml_id)

        if missing:
            create_values = [expected[xml_id].copy() for xml_id in missing]
            if model == "zoo.living.zone":
                for values in create_values:
                    values["zookeeper_ids"] = [Command.set([values["zookeeper_id"]])]
            created = model_records.create(create_values)
            xml_model.create([
                {
                    "module": MODULE, "name": xml_id.split(".", 1)[1],
                    "model": model, "res_id": record.id, "noupdate": True,
                }
                for xml_id, record in zip(missing, created, strict=True)
            ])
            if model in ("zoo.zookeeper", "zoo.animal") and any(created.mapped("image_1920")):
                raise ValueError(f"{model}: an unexpected default picture was applied.")
            bound.update(zip(missing, created, strict=True))
        created_counts[model] = len(missing)
    return bound, expected, created_counts


def verify_import(env, bound, expected, currency):
    env.flush_all()
    env.invalidate_all(flush=False)
    for xml_id, record in bound.items():
        if env.ref(xml_id, raise_if_not_found=False) != record:
            raise ValueError(f"{xml_id}: External ID could not be verified.")
        check_values(xml_id, record, expected[xml_id])

    keepers = env["zoo.zookeeper"].search([])
    zones = env["zoo.living.zone"].search([])
    animals = env["zoo.animal"].search([])
    counts = {records._name: len(records) for records in (keepers, zones, animals)}
    if counts != EXPECTED_COUNTS:
        raise ValueError(f"Unexpected record counts: {counts}.")
    zone_counts = {zone.name: zone.animal_count for zone in zones}
    if zone_counts != EXPECTED_ZONE_COUNTS:
        raise ValueError(f"Unexpected living zone counts: {zone_counts}.")
    # The original CSV identifies leads only. Additional team members remain independent.
    lead_counts = {}
    for keeper in keepers:
        led_zones = zones.filtered(lambda zone: zone.zookeeper_id == keeper)
        lead_counts[keeper.name] = (len(led_zones), sum(led_zones.mapped("animal_count")))
    zones._check_zookeeper_team()
    if lead_counts != EXPECTED_LEAD_COUNTS:
        raise ValueError(f"Unexpected zookeeper lead counts: {lead_counts}.")
    if keepers.mapped("currency_id") != currency:
        raise ValueError("Expected THB on every zookeeper profile.")
    total = sum(Decimal(str(keeper.monthly_salary)) for keeper in keepers)
    average = total / len(animals)
    if (total, average) != (Decimal("205000"), Decimal("10250")):
        raise ValueError(f"Unexpected total or average salary: {total}, {average} THB.")
    if any(animal.zookeeper_id != animal.zone_id.zookeeper_id for animal in animals):
        raise ValueError("An animal's related zookeeper does not match its zone's zookeeper.")
    milo = bound[f"{MODULE}.zoo_uat_animal_milo"]
    if milo.name != "Milo" or milo.age != 0:
        raise ValueError("Expected Milo to have age zero.")
    return counts, zone_counts, lead_counts, total, average


def run_import(env):
    database = os.environ.get("ZOO_IMPORT_DATABASE", "zoo_db")
    if env.cr.dbname != database:
        raise ValueError(f"Expected {database}, connected to {env.cr.dbname}.")
    directory = source_directory()
    commit = os.environ.get("ZOO_IMPORT_COMMIT") == "1"
    try:
        datasets = read_sources(directory)
        currency = env["res.currency"].search([("name", "=", "THB")])
        if len(currency) != 1:
            raise ValueError("Expected one active THB currency in Odoo.")
        bound, expected, created = import_records(env, datasets, currency)
        counts, zone_counts, lead_counts, total, average = verify_import(env, bound, expected, currency)
        if commit and any(created.values()):
            env.cr.commit()
            outcome = "Committed"
        else:
            env.cr.rollback()
            outcome = "Verified existing import" if not any(created.values()) else "Dry run rolled back"
    except Exception:
        env.cr.rollback()
        raise

    print(f"{outcome} in {env.cr.dbname} using {directory.resolve()}")
    for model, count in counts.items():
        print(f"{model}: {count}/{EXPECTED_COUNTS[model]}, created {created[model]}, "
              f"matching existing {count - created[model]}")
    for zone, count in zone_counts.items():
        print(f"{zone}: {count} animals")
    for keeper, (zone_count, animal_count) in lead_counts.items():
        print(f"{keeper}: {zone_count} lead zones, {animal_count} animals in those zones")
    print(f"Monthly salary total: {total:,.2f} THB")
    print(f"Average salary cost per animal: {average:,.2f} THB")
    print("External IDs, animal taxonomy, zone/keeper links, and Milo's age of zero verified.")


if "env" not in globals():
    raise SystemExit("Run this file through Odoo Shell with database zoo_db.")
run_import(env)
