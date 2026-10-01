import json
from pathlib import Path
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError

from scheduling.services.official_holiday_sync import sync_year


class Command(BaseCommand):
    help = "همگام‌سازی تعطیلات رسمی کشور"

    def add_arguments(self, parser):
        parser.add_argument("--year", type=int, required=True, dest="year")
        parser.add_argument("--file", dest="file_path")
        parser.add_argument("--url", dest="url")
        parser.add_argument("--source-url", dest="source_url")
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        year = options["year"]
        file_path = options.get("file_path")
        url = options.get("url")
        payload = None

        if file_path and url:
            raise CommandError("فقط یکی از --file یا --url را وارد کنید.")

        try:
            if file_path:
                payload = json.loads(Path(file_path).read_text(encoding="utf-8"))
            elif url:
                request = Request(url, headers={"User-Agent": "PileParvaneh/official-holiday-sync"})
                with urlopen(request, timeout=20) as response:
                    payload = json.load(response)

            result = sync_year(
                year,
                force=options["force"] or bool(file_path or url),
                payload=payload,
                source_url=options.get("source_url") or url or "",
            )
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(self.style.SUCCESS(
            f"سال {year}: {result.get('status')} - {result.get('count', 0)} تعطیلی"
        ))
