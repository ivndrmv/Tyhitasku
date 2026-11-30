"""
Description: Product search module that searches the Euronics database
             and returns products matching the user's search query.
Author: Ivan
"""

import sqlite3
from pathlib import Path
from urllib.parse import urljoin


def otsi_tooteid(otsing):
    """
    Searches for products by name across all database tables.
    Returns a list of matching products with their categories and URLs.
    """

    # Normalize the search query and locate the database.
    otsing = otsing.strip().casefold()
    andmebaas = Path(__file__).resolve().parent / "euronics" / "euronics.db"

    # Connect to the database in read-only mode.
    conn = sqlite3.connect(andmebaas.as_uri() + "?mode=ro", uri=True)

    # Allow access to database rows by column names.
    conn.row_factory = sqlite3.Row

    # Enable case-insensitive search, including Estonian letters.
    conn.create_function("casefold", 1, lambda nimi: (nimi or "").casefold())

    try:
        # Retrieve all product category tables from the database.
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT GLOB 'sqlite_*'"
        )
        tabelid = cursor.fetchall()
        tooted = []

        # Search for matching products in each category table.
        for tabel in tabelid:
            tabeli_nimi = tabel["name"]
            sql_nimi = tabeli_nimi.replace('"', '""')

            # Search by product name or return all products if the query is empty.
            cursor.execute(
                f"SELECT * FROM \"{sql_nimi}\" WHERE instr(casefold(name), ?) > 0 OR ? = ''",
                (otsing, otsing),
            )

            # Convert matching rows into dictionaries.
            for rida in cursor.fetchall():
                toode = dict(rida)

                # Add the category name and complete product URL.
                toode["category"] = tabeli_nimi.replace("_", " ")
                toode["url"] = urljoin(
                    "https://www.euronics.ee/", toode["product_link"] or ""
                )

                # Add the product to the search results.
                tooted.append(toode)

        return tooted

    finally:
        # Close the database connection even if an error occurs.
        conn.close()


# Test the search function when running this file directly.
if __name__ == "__main__":
    tulemused = otsi_tooteid(input("Sisesta toote nimi: "))

    # Display matching product names and the total number of results.
    for toode in tulemused:
        print(toode["name"])

    print("Leitud tooteid:", len(tulemused))
