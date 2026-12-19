"""
Tests for CLI interface argument parsing and runner commands.
"""

from ingestion.cli import build_parser, IngestionEngine


def test_cli_parser_arguments():
    parser = build_parser()

    # Category command
    args = parser.parse_args(["--category", "eligibility"])
    assert args.category == "eligibility"
    assert args.resume is False

    # Resume flag
    args = parser.parse_args(["--category", "fee_structure", "--resume"])
    assert args.category == "fee_structure"
    assert args.resume is True

    # Dry-run flag
    args = parser.parse_args(["--category", "admission_policies", "--dry-run"])
    assert args.dry_run is True

    # Status flag
    args = parser.parse_args(["--status"])
    assert args.status is True

    # Validate flag
    args = parser.parse_args(["--validate"])
    assert args.validate is True
