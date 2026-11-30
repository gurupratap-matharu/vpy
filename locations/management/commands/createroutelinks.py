import random
from argparse import ArgumentParser

from django.core.management.base import BaseCommand

from locations.models import RoutePage


class Command(BaseCommand):
    help = "Programmatically interlink a route page to other relevant pages."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("page_id", type=int)

    def handle(self, *args, **options) -> str:
        self.created = 0
        self.page_id = options.get("page_id")
        self.route_page = RoutePage.objects.get(id=self.page_id)
        self.o_code, self.d_code = self.route_page.code.split("-")

        title = self.route_page.title.split(":")[0]
        self.o_name, self.d_name = title.split(" a ")

        # we directly create a list from get_links and attach it
        self.route_page.links = [self.get_links()]
        revision = self.route_page.save_revision()
        if self.route_page.live:
            revision.publish()

        self.success(f"Added {self.created} links")
        return "Done"

    def get_links(self) -> tuple[str, dict]:
        items = [
            self.get_departure_pages(),
            self.get_arrival_pages(),
            self.get_other_pages(),
        ]
        items = [x for x in items if x is not None]

        title = random.choice(
            (
                "Explorá horarios de ómnibus y otras rutas frecuentes",
                "Horarios y rutas de ómnibus más buscadas",
                "Horarios y pasajes de colectivos en rutas populares",
                "Otras rutas y horarios de colectivos en Paraguay",
            )
        )
        data = {
            "title": title,
            "item": items,
        }
        return ("Routes", data)

    def get_departure_pages(self) -> list[dict]:
        qs = RoutePage.objects.filter(code__startswith=self.o_code)
        qs = qs.exclude(id=self.page_id)
        qs = qs.order_by("?")[:12]
        self.created += qs.count()

        link_text = self.get_link_text()
        items = [
            {
                "title": f"{link_text} {page.title.split(':')[0]}",
                "page": page,
            }
            for page in qs
        ]

        data = {
            "title": f"Salidas de {self.o_name}",
            "item": items,
        }
        return data

    def get_arrival_pages(self) -> list[dict]:
        qs = RoutePage.objects.filter(code__endswith=self.d_code)
        qs = qs.exclude(id=self.page_id)
        qs = qs.order_by("?")[:12]
        self.created += qs.count()

        if not qs:
            return

        link_text = self.get_link_text()

        items = [
            {
                "title": f"{link_text} {page.title.split(':')[0]}",
                "page": page,
            }
            for page in qs
        ]
        data = {
            "title": f"Llegadas a {self.d_name}",
            "item": items,
        }
        return data

    def get_other_pages(self) -> list[dict]:
        items = []

        title = random.choice(
            (
                "Rutas en la región",
                "Conexiones cercanas",
                "Rutas relacionadas",
            )
        )

        # 1. Get reverse route if exists
        code = f"{self.d_code}-{self.o_code}"
        qs1 = RoutePage.objects.filter(code=code)

        # 2. Get a few outbound routes from the destination
        qs2 = RoutePage.objects.filter(code__startswith=self.d_code)
        qs2 = qs2.order_by("?")[:6]

        # 3. Add the most popular routes
        popular_routes = (
            "ASU-CDE",
            "ASU-ENC",
            "ASU-PJC",
            "ASU-CON",
            "CDE-ASU",
            "ENC-ASU",
        )
        qs3 = RoutePage.objects.filter(code__in=popular_routes)

        # 3. Merge all qs
        qs = qs1 | qs2 | qs3
        self.created += qs.count()

        items = [
            {
                "title": f"Buses de {page.title.split(':')[0]}",
                "page": page,
            }
            for page in qs
        ]

        data = {
            "title": title,
            "item": items,
        }
        return data

    def get_link_text(self) -> str:
        return random.choice(
            (
                "Buses de",
                "Horarios de",
                "Colectivos de",
            )
        )

    def success(self, msg) -> None:
        self.stdout.write(self.style.SUCCESS(msg))
