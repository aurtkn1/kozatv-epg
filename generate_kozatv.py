
import re
import requests
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

URL = "https://www.kozatv.com.tr/canli"
OUTPUT_FILE = "kozatv.xml"

CHANNEL_ID = "kozatv.tr"
TIMEZONE = ZoneInfo("Europe/Istanbul")


def get_programs():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(
        URL,
        headers=headers,
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    programs = []

    for link in soup.find_all("a", title=True):
        title = link.get("title", "").strip()

        match = re.search(
            r"(\d{2}:\d{2})\s*[–-]\s*(\d{2}:\d{2})\s+(.+?)\s*[·•]\s*(.+)",
            title
        )

        if not match:
            continue

        start, end, name, presenter = match.groups()

        programs.append({
            "start": start,
            "end": end,
            "name": name.strip(),
            "presenter": presenter.strip()
        })

    unique = {}

    for program in programs:
        unique[program["start"]] = program

    programs = sorted(
        unique.values(),
        key=lambda x: x["start"]
    )

    if not programs:
        raise Exception(
            "Yayin akisi bulunamadi. XML dosyasi korunuyor."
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

    ET.SubElement(channel, "display-name", {
        "lang": "tr"
    }).text = "Koza TV"

    ET.SubElement(channel, "icon", {
        "src": "https://www.kozatv.com.tr/favicon.ico"
    })

    for program in programs:
        start = make_timestamp(today, program["start"])
        stop = make_timestamp(today, program["end"])

        if stop <= start:
            stop += timedelta(days=1)

        programme = ET.SubElement(tv, "programme", {
            "start": start.strftime("%Y%m%d%H%M%S %z"),
            "stop": stop.strftime("%Y%m%d%H%M%S %z"),
            "channel": CHANNEL_ID
        })

        ET.SubElement(programme, "title", {
            "lang": "tr"
        }).text = program["name"]

        ET.SubElement(programme, "sub-title", {
            "lang": "tr"
        }).text = program["presenter"]

        ET.SubElement(programme, "desc", {
            "lang": "tr"
        }).text = (
            program["name"] + " - " + program["presenter"]
        )

        ET.SubElement(programme, "category", {
            "lang": "tr"
        }).text = "Program"

    tree = ET.ElementTree(tv)
    ET.indent(tree, space="  ")

    tree.write(
        OUTPUT_FILE,
        encoding="utf-8",
        xml_declaration=True
    )

    print("KOZA TV GUNLUK EPG BASARIYLA OLUSTURULDU")
    print("Tarih:", today)
    print("Program sayisi:", len(programs))
    print("Dosya:", OUTPUT_FILE)

    for program in programs:
        print(
            program["start"],
            "-",
            program["end"],
            program["name"],
            "-",
            program["presenter"]
        )


if __name__ == "__main__":
    programs = get_programs()
    create_xml(programs)
