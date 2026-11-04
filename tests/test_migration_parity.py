"""`differences()` from scripts/check_migration_parity.py.

The script isn't part of the `alerts` package (it's a standalone operator
tool, run against a migrated database rather than imported), so it's loaded
by path here instead of a normal import. Only `differences()` is exercised:
it's the actual comparison logic, and the only part that doesn't require a
real database connection.
"""
import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).parent.parent / "scripts" / "check_migration_parity.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_migration_parity", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_migration_parity = _load_module()
differences = check_migration_parity.differences


def test_identical_schemas_have_no_differences():
    schema = {"monitors": {"id", "name"}, "incidents": {"id", "monitor_id"}}

    assert differences(schema, schema) == []


def test_a_table_only_in_the_models_is_reported():
    models = {"monitors": {"id"}, "widgets": {"id"}}
    migrated = {"monitors": {"id"}}

    assert differences(models, migrated) == [
        "widgets: in the models but no migration creates it"
    ]


def test_a_table_only_in_the_migrations_is_reported():
    models = {"monitors": {"id"}}
    migrated = {"monitors": {"id"}, "legacy_widgets": {"id"}}

    assert differences(models, migrated) == [
        "legacy_widgets: created by a migration but no model declares it"
    ]


def test_a_column_missing_from_the_migrations_is_reported():
    models = {"monitors": {"id", "name", "tag"}}
    migrated = {"monitors": {"id", "name"}}

    assert differences(models, migrated) == [
        "monitors: columns missing from the migrations: ['tag']"
    ]


def test_a_column_the_models_no_longer_declare_is_reported():
    models = {"monitors": {"id", "name"}}
    migrated = {"monitors": {"id", "name", "legacy_flag"}}

    assert differences(models, migrated) == [
        "monitors: columns the models no longer declare: ['legacy_flag']"
    ]


def test_missing_and_extra_columns_on_the_same_table_are_both_reported():
    models = {"monitors": {"id", "tag"}}
    migrated = {"monitors": {"id", "legacy_flag"}}

    assert differences(models, migrated) == [
        "monitors: columns missing from the migrations: ['tag']",
        "monitors: columns the models no longer declare: ['legacy_flag']",
    ]


def test_tables_are_reported_in_sorted_order():
    models = {"zebra": {"id"}, "alpha": {"id"}}
    migrated = {}

    problems = differences(models, migrated)

    assert [p.split(":")[0] for p in problems] == ["alpha", "zebra"]


def test_no_tables_at_all_has_no_differences():
    assert differences({}, {}) == []


def test_main_reports_a_usage_error_without_a_database_url():
    assert check_migration_parity.main(["check_migration_parity.py"]) == 2


def test_main_reports_a_usage_error_with_too_many_arguments():
    assert check_migration_parity.main(["check_migration_parity.py", "a", "b"]) == 2
