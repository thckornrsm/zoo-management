# Zoo Management technical design

## Relationships

```mermaid
erDiagram
    ZOOKEEPER ||--o{ LIVING_ZONE : leads
    ZOOKEEPER }|--o{ LIVING_ZONE : "team member"
    POSITION ||--o{ ZOOKEEPER : "job title"
    RESPONSIBILITY }o--o{ ZOOKEEPER : "general duty"
    LIVING_ZONE ||--o{ ANIMAL : houses
    ANIMAL_CATEGORY ||--o{ SPECIES : classifies
    ANIMAL_CATEGORY ||--o{ ANIMAL : classifies
    SPECIES ||--o{ ANIMAL : identifies
    CURRENCY ||--o{ ZOOKEEPER : "salary currency"
```

## Operational rules

- An animal has one zone and a compatible category and species. The zone supplies the animal's lead and its read-only team. The existing species domain, ORM validation, and database reference constraint apply.
- A zone has at least one assigned zookeeper. Its required lead must belong to the team. Team edits keep the selected lead visible. If the lead is removed from the team, add them back or choose a replacement before saving. Picking a new lead keeps the current team.
- The zone owns team updates. The zookeeper profile reads the reverse of the same Many2many table. ORM validation and restrictive references protect the relationships. Used positions, responsibilities, and assigned zookeepers must be unlinked from their assignments before deletion.
- Position names and responsibility names are required and unique ignoring case. Responsibilities are optional general duties that apply to the person across their assigned zones.
- Smart buttons use the same team and zone relations as the counters. Zookeeper animal counts represent distinct animals living in jointly managed zones. Team members can therefore see the same animals in their respective counts.
- Add Animal uses the existing native Animal form and the current zone as a context default. The form makes the zone read-only and the create method enforces that value in the dedicated action.

## CSV import

`scripts/import_test_data.py` maps each species name in the UAT CSV files to its category and reuses or creates the matching species and position records. The CSV lead initializes the team for a newly imported zone. The importer checks External IDs and reports changed CSV-owned values. Extra team members and general duty assignments are outside the CSV and are preserved.

## Scope and future work

The current design gives each zookeeper a job title and general duties. Add per-zone duties or scheduling as separate enhancements if the business needs them. The module supports coordination and more consistent records. Financial savings would require separate measurement.
