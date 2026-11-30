import sqlite3
from pathlib import Path
from urllib.parse import urljoin


def otsi_tooteid(otsing):
    otsing = otsing.strip().casefold()
    andmebaas = Path(__file__).resolve().parent.parent / "euronics" / "euronics.db"

    conn = sqlite3.connect(andmebaas.as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.create_function("casefold", 1, lambda nimi: (nimi or "").casefold())

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT GLOB 'sqlite_*'"
        )
        tabelid = cursor.fetchall()
        tooted = []

        for tabel in tabelid:
            tabeli_nimi = tabel["name"]
            sql_nimi = tabeli_nimi.replace('"', '""')
            cursor.execute(
                f"SELECT * FROM \"{sql_nimi}\" WHERE instr(casefold(name), ?) > 0 OR ? = ''",
                (otsing, otsing),
            )

            for rida in cursor.fetchall():
                toode = dict(rida)
                toode["category"] = tabeli_nimi.replace("_", " ")
                toode["url"] = urljoin(
                    "https://www.euronics.ee/", toode["product_link"] or ""
                )
                tooted.append(toode)

        return tooted
    finally:
        conn.close()
