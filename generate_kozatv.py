
import os
import re
import requests
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

URL = "https://www.kozatv.com.tr/canli"
OUTPUT_FILE = "kozatv.xml"
TEMP_FILE = "kozatv.xml.tmp"

CHANNEL_ID = "kozatv.tr"
TIMEZONE = ZoneInfo("Europe/Istanbul")


def get_programs():
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        )
    }

    response = requests.get(
        URL,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    programs = []

    pattern = re.compile(
        r"(\d{2}:\d{2})\s*[–-]\s*"
        r"(\d{2}:\d{2})\s+"
        r"(.+?)\s*[·•]\s*(.+)"
    )

    for link in soup.find_all("a", title=True):
        title = link.get("title", "").strip()

        match = pattern.search(title)

        if not match:
            continue

        start, end, name, presenter = match.groups()

        try:
            datetime.strptime(start, "%H:%M")
            datetime.strptime(end, "%H:%M")
        except ValueError:
            print("Gecersiz saat atlandi:", title)
            continue

        name = name.strip()
        presenter = presenter.strip()

        if not name:
            continue

        programs.append({
            "start": start,
            "end": end,
            "name": name,
            "presenter": presenter
        })

    # Baslangic saatine gore tekrar eden kayitlari temizle.
    unique = {}

    for program in programs:
        unique[program["start"]] = program

    programs = sorted(
        unique.values(),
        key=lambda x: x["start"]
    )

    if not programs:
        raise Exception(
            "Yayin akisi bulunamadi. "
            "Mevcut XML dosyasi korunuyor."
        )

    return programs


def make_timestamp(date, clock):
    hour, minute = map(int, clock.split(":"))

    return datetime(
        date.year,
        date.month,
        date.day,
        hour,
        minute,
        0,
        tzinfo=TIMEZONE
    )


def create_xml(programs):

    today = datetime.now(TIMEZONE).date()

    tv = ET.Element("tv", {
        "source-info-name": "Koza TV",
        "source-info-url": "https://www.kozatv.com.tr/"
    })

    channel = ET.SubElement(tv, "channel", {
        "id": CHANNEL_ID
    })

    ET.SubElement(
        channel,
        "display-name",
        {"lang": "tr"}
    ).text = "Koza TV"

    ET.SubElement(
        channel,
        "icon",
        {"src": "https://www.kozatv.com.tr/favicon.ico"}
    )

    for program in programs:

        start = make_timestamp(
            today,
            program["start"]
        )

        stop = make_timestamp(
            today,
            program["end"]
        )

        # Gece yarısını gecen programlar.
        if stop <= start:
            stop += timedelta(days=1)

        programme = ET.SubElement(
            tv,
            "programme",
            {
                "start": start.strftime("%Y%m%d%H%M%S %z"),
                "stop": stop.strftime("%Y%m%d%H%M%S %z"),
                "channel": CHANNEL_ID
            }
        )

        ET.SubElement(
            programme,
            "title",
            {"lang": "tr"}
        ).text = program["name"]

        ET.SubElement(
            programme,
            "sub-title",
            {"lang": "tr"}
        ).text = program["presenter"]

        ET.SubElement(
            programme,
            "desc",
            {"lang": "tr"}
        ).text = (
            program["name"] + " - " + program["presenter"]
        )

        ET.SubElement(
            programme,
            "category",
            {"lang": "tr"}
        ).text = "Program"

    tree = ET.ElementTree(tv)

    ET.indent(tree, space="  ")

    # Once gecici dosyaya yaz.
    # XML olusturulamazsa eski dosya korunur.
    tree.write(
        TEMP_FILE,
        encoding="utf-8",
        xml_declaration=True
    )

    # Basarili yazimdan sonra asil dosyayi guncelle.
    os.replace(TEMP_FILE, OUTPUT_FILE)

    print("=" * 45)
    print("KOZA TV EPG BASARIYLA OLUSTURULDU")
    print("=" * 45)

    print("Tarih:", today)
    print("Saat:", datetime.now(TIMEZONE).strftime("%H:%M:%S"))
    print("Program sayisi:", len(programs))
    print("Dosya:", OUTPUT_FILE)

    print("-" * 45)

    for program in programs:
        print(
            program["start"],
            "-",
            program["end"],
            program["name"],
            "-",
            program["presenter"]
        )

    print("=" * 45)


def main():

    print("KOZA TV EPG BASLATILIYOR")

    programs = get_programs()

    print("Alinan program sayisi:", len(programs))

    create_xml(programs)


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("EPG HATASI:", str(error))

        if os.path.exists(TEMP_FILE):
            os.remove(TEMP_FILE)

        raise
