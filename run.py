"""Command-line entry point for CivicPulse."""
import argparse
import logging

from app.config import DATABASE_PATH, HOST, PORT
from app.database import Database
from app.server import run_server
from app.services import CivicPulseService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CivicPulse complaint intelligence system")
    parser.add_argument("--demo", action="store_true", help="Reset and load the fictional sample dataset before starting")
    parser.add_argument("--reset", action="store_true", help="Reset the SQLite database and exit")
    parser.add_argument("--analyze", action="store_true", help="Recalculate stored complaint analysis and exit")
    parser.add_argument("--warnings", action="store_true", help="Recalculate incidents and early warnings and exit")
    parser.add_argument("--host", default=HOST, help="Server host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=PORT, help="Server port (default: 8000)")
    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    args = build_parser().parse_args(); database = Database(); service = CivicPulseService(database)
    if args.reset:
        database.reset(); print(f"Database reset: {DATABASE_PATH}"); return
    if args.demo:
        database.reset(); service = CivicPulseService(database); count = service.load_demo_data(); print(f"Loaded {count} demo complaints.")
    if args.analyze:
        service.reanalyze_all(); print("Complaint analysis recalculated.")
    if args.warnings:
        incidents = service.refresh_incidents(); warnings = service.refresh_warnings(); print(f"Generated {len(incidents)} incidents and {len(warnings)} early warnings.")
    run_server(service, args.host, args.port)

if __name__ == "__main__":
    main()
