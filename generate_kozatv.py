
import re
import requests
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

URL = "https://www.kozatv.com.tr/canli"
OUTPUT_FILE = Path("kozatv.xml")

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
            "Yayin akisi bulunamadi. Site HTML yapisi degismis olabilir."
        )

    return programs


def make_timestamp(date, clock):
    hour, minute = map(int, clock.split(":"))

    dt = datetime(
        date.year,
        date.month,
        date.day,
        hour,
        minute,
        tzinfo=TIMEZONE
    )

    return dt


def load_existing():
    if not OUTPUT_FILE.exists():
        return ET.Element("tv", {
            "source-info-name": "Koza TV",
            "source-info-url": "https://www.kozatv.com.tr/"
        })

    try:
        return ET.parse(OUTPUT_FILE).getroot()
    except ET.ParseError:
        print("Mevcut XML okunamadi. Yeni dosya olusturuluyor.")
        return ET.Element("tv", {
            "source-info-name": "Koza TV",
            "source-info-url": "https://www.kozatv.com.tr/"
        })


def add_channel(root):
    for channel in root.findall("channel"):
        if channel.get("id") == CHANNEL_ID:
            return

    channel = ET.SubElement(root, "channel", {
        "id": CHANNEL_ID
    })

    ET.SubElement(channel, "display-name", {
        "lang": "tr"
    }).text = "Koza TV"

    ET.SubElement(channel, "icon", {
        "src": "https://www.kozatv.com.tr/favicon.ico"
    })


def update_epg(programs):
    today = datetime.now(TIMEZONE).date()

    first_day = today - timedelta(days=6)

    root = load_existing()

    add_channel(root)

    # Son 7 gun disindaki eski kayitlari sil
    for programme in list(root.findall("programme")):
        start_value = programme.get("start", "")

        try:
            program_date = datetime.strptime(
                start_value[:14],
                "%Y%m%d%H%M%S"
            ).date()

            if not (first_day <= program_date <= today):
                root.remove(programme)

        except ValueError:
            root.remove(programme)

    # Bugunun eski kayitlarini kaldir ve yenilerini ekle
    for programme in list(root.findall("programme")):
        start_value = programme.get("start", "")

        try:
            program_date = datetime.strptime(
                start_value[:14],
                "%Y%m%d%H%M%S"
            ).date()

            if program_date == today:
                root.remove(programme)

        except ValueError:
            continue

    # Bugunun yayin akisini ekle
    for program in programs:
        start = make_timestamp(today, program["start"])
        stop = make_timestamp(today, program["end"])

        if stop <= start:
            stop += timedelta(days=1)

        programme = ET.SubElement(root, "programme", {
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

    # Tarihe ve saate gore sirala
    channel_elements = root.findall("channel")
    programme_elements = root.findall("programme")

    for element in programme_elements:
        root.remove(element)

    programme_elements.sort(
        key=lambda x: x.get("start", "")
    )

    for element in programme_elements:
        root.append(element)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")

    tree.write(
        OUTPUT_FILE,
        encoding="utf-8",
        xml_declaration=True
    )

    print("KOZA TV EPG BASARIYLA GUNCELLENDI")
    print("Bugun eklenen program:", len(programs))
    print("Ilk tarih:", first_day)
    print("Son tarih:", today)
    print("Toplam program:", len(programme_elements))
    print("Dosya:", OUTPUT_FILE)


if __name__ == "__main__":
    programs = get_programs()
    update_epg(programs)
