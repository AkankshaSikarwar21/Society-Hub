
import hashlib
import json

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from maintenance.models import MaintenanceTicket

class Command(BaseCommand):
    help = "Import synthetic maintenance tickets from a JSONL dataset."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            default=str(settings.BASE_DIR / "datasets" / "tickets_train.jsonl"),
            help="Path to the JSONL dataset.",
        )
        parser.add_argument(
            "--commit",
            action="store_true",
            help="Actually save records. Without this option, only preview.",
        )

    def handle(self, *args, **options):
        file_path = Path(options["file"])

        if not file_path.exists():
            raise CommandError(f"Dataset file not found: {file_path}")

        commit = options["commit"]

        total = 0
        maintenance_count = 0
        invalid_count = 0
        candidates = []

        self.stdout.write(f"Reading dataset: {file_path}")

        # Read and validate the dataset.
        with file_path.open("r", encoding="utf-8") as dataset:
            for line_number, raw_line in enumerate(dataset, start=1):
                if not raw_line.strip():
                    continue

                total += 1

                try:
                    record = json.loads(raw_line)
                except json.JSONDecodeError:
                    invalid_count += 1
                    continue

                if record.get("is_maintenance_request") is not True:
                    continue

                maintenance_count += 1

                issues = record.get("issues") or []

                if not isinstance(issues, list):
                    issues = []

                first_issue = issues[0] if issues and isinstance(issues[0], dict) else {}

                category = str(first_issue.get("category") or "other").upper()
                sub_category = str(
                    first_issue.get("sub_category")
                    or first_issue.get("subcategory")
                    or ""
                )
                location = str(first_issue.get("location") or "")

                urgency = str(first_issue.get("urgency") or "MEDIUM").upper()

                valid_urgencies = {
                    choice for choice, label in MaintenanceTicket.Urgency.choices
                }

                if urgency not in valid_urgencies:
                    urgency = "MEDIUM"

                ticket_text = (
                    record.get("ticket_text")
                    or record.get("text")
                    or record.get("description")
                    or ""
                )

                if not isinstance(ticket_text, str):
                    ticket_text = json.dumps(ticket_text, ensure_ascii=False)

                source_id = hashlib.sha256(
                    f"{line_number}:{raw_line}".encode("utf-8")
                ).hexdigest()

                entry_required = record.get("entry_required", False)

                if isinstance(entry_required, str):
                    entry_required = entry_required.strip().lower() in {
                        "true", "yes", "1"
                    }
                else:
                    entry_required = bool(entry_required)

                candidates.append(
                    MaintenanceTicket(
                        source_id=source_id,
                        ticket_text=ticket_text,
                        category=category,
                        sub_category=sub_category,
                        location=location,
                        urgency=urgency,
                        issues=issues,
                        vendor_type=str(record.get("vendor_type") or ""),
                        entry_required=entry_required,
                    )
                )

        # Identify records that are already in the database.
        candidate_ids = [ticket.source_id for ticket in candidates]

        existing_ids = set()

        for start in range(0, len(candidate_ids), 500):
            batch_ids = candidate_ids[start:start + 500]

            existing_ids.update(
                MaintenanceTicket.objects.filter(
                    source_id__in=batch_ids
                ).values_list("source_id", flat=True)
            )

        new_tickets = [
            ticket
            for ticket in candidates
            if ticket.source_id not in existing_ids
        ]

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Import preview"))
        self.stdout.write(f"Total dataset records: {total}")
        self.stdout.write(f"Maintenance requests: {maintenance_count}")
        self.stdout.write(f"Invalid JSON lines: {invalid_count}")
        self.stdout.write(f"Already imported: {len(existing_ids)}")
        self.stdout.write(f"New records available: {len(new_tickets)}")

        if not commit:
            self.stdout.write("")
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN ONLY: No database records were changed."
                )
            )
            self.stdout.write(
                "Use --commit after reviewing this preview to import."
            )
            return

        # Save records only when --commit is explicitly supplied.
        created_count = 0

        with transaction.atomic():
            for start in range(0, len(new_tickets), 500):
                batch = new_tickets[start:start + 500]

                MaintenanceTicket.objects.bulk_create(
                    batch,
                    batch_size=500,
                    ignore_conflicts=True,
                )

            # Count only newly inserted records.
            imported_ids = set()

            for start in range(0, len(candidate_ids), 500):
                batch_ids = candidate_ids[start:start + 500]

                imported_ids.update(
                    MaintenanceTicket.objects.filter(
                        source_id__in=batch_ids
                    ).values_list("source_id", flat=True)
                )

            created_count = len(imported_ids - existing_ids)

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Import completed. New records imported: {created_count}"
            )
        )