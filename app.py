import sqlite3
from contextlib import closing
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin

import euronics_bs4_sqlite3 as get_euronics_db

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "euronics" / "euronics.db"
CSS_PATH = BASE_DIR / "static" / "main-style.css"
WEBSITE = "https://www.euronics.ee"
HOST = "127.0.0.1"
PORT = 5000


def get_all_products() -> list[dict]:
    # mode=ro: read only, and no empty database is created if the file is missing
    uri = f"{DB_PATH.as_uri()}?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        table_name_input = input("Enter product category: ")
        if table_name_input:
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
                (table_name_input,),
            ).fetchall()
        else:
            # the scraper makes one table per category, so find all table names
            tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()

        products = []
        for table in tables:
            table_name = table["name"]
            # table names can't be ? parameters, so quote them
            rows = conn.execute(f'SELECT * FROM "{table_name}"').fetchall()

            for row in rows:
                product = dict(row)
                product["category"] = table_name.replace("_", " ")
                product["url"] = urljoin(WEBSITE, product["product_link"] or "")
                products.append(product)

    return products


def euro(value) -> str:
    """29.9 -> '29,90 €'"""
    try:
        return f"{float(value):.2f} €".replace(".", ",")
    except (TypeError, ValueError):
        return f"{value} €" if value else "–"


def render_row(product: dict) -> str:
    # escape() stops scraped text from being treated as HTML
    name = escape(str(product["name"] or ""))
    # ! adding this img src
    img_url = str(product["image_link"] or "")
    category = escape(product["category"])
    url = escape(product["url"])
    discount_price = escape(euro(product["discount_price"]))

    regular_price = ""
    if product["regular_price"] is not None:
        regular_price = f"<del>{escape(euro(product['regular_price']))}</del>"

    discount = ""
    if product["discount_percentage"]:
        percentage = round(product["discount_percentage"])
        discount = f"{percentage}%"
    # if value was None
    else:
        discount = "-"

    return f"""
            <li class="product-row">
              <div class="product-info">
                <img class="product-img" src="{img_url}" alt="" />
                <div>
                  <h2>{name}</h2>
                  <p><span class="shop-tag">Euronics</span> {category}</p>
                </div>
              </div>
              <div class="price">
                <del>{regular_price}</del>
                <span>{discount_price}</span>
              </div>
              <div class="discount">
                <span>{discount}</span>
              </div>
              <a
                class="shop-link"
                href="{url}"
                target="_blank"
                rel="noopener noreferrer"
                >Vaata poes <span aria-hidden="true">&nearr;</span></a
              >
            </li>
            """


def render_page(products: list[dict]) -> str:
    rows = "".join(render_row(product) for product in products)
    count = len(products)
    count_word = "pakkumine" if count == 1 else "pakkumist"
    # end_text = "Pakkumisi rohkem ei leitud." if products else "Pakkumisi ei leitud."

    return f"""<!doctype html>
<html lang="et">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <link rel="stylesheet" href="/static/main-style.css" />
    <title>Otsingutulemused</title>
  </head>
  <body>
    <div class="page">
      <header class="site-header">
        <a class="logo" href="MainV2-leht.html">
          <!-- <img src="/static/Images/wallet-128-roheline.png" alt="" /> -->
          <span>tühitasku</span>
        </a>

        <form
          class="search-bar search-bar--compact"
          action="/search"
          method="GET"
        >
          <div class="search-field">
            <!-- <img src="/static/Images/search-icon.svg" alt="" class="search-icon" /> -->

            <input type="text" name="query" aria-label="Otsing" />
          </div>
          <button type="submit">Otsi soodukaid</button>
        </form>
      </header>

      <main class="results">
        <div class="results-head">
          <div>
            <h1>Kõik tooted</h1>
            <p>Leiti {count} {count_word} 1 poest</p>
          </div>
        </div>

        <div class="product-list-wrapper">
          <div class="product-list-head" aria-hidden="true">
            <div>Toode ja pood</div>
            <div>Hind</div>
            <div>Soodustus</div>
            <div></div>
          </div>

          <ul class="product-list">
            {rows}
          </ul>
        </div>
      </main>
    </div>

    <footer>
      <div class="footer-brand">
        <a class="logo" href="MainV2-leht.html">
          <!-- <img src="/static/Images/wallet-128-valge.png" alt="" /> -->
          <span>tühitasku</span>
        </a>
        <p class="slogan">Vähem kulutamist. Rohkem leidmist.</p>
      </div>

      <nav>
        <a href="Meist-leht.html">Meist</a>
        <a href="Kontakt-leht.html">Kontakt</a>
        <a href="Kasutustingimused-leht.html">Kasutustingimused</a>
      </nav>

      <p class="copyright">
        &copy; 2026 Tühitasku. Kõik õigused on KINDLASTI kaitstud.
      </p>
    </footer>
  </body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = self.path.split("?")[0]

        if path == "/":
            self.show_products()
        elif path == "/static/main-style.css":
            self.show_css()
        else:
            self.send_error(404)

    def show_products(self) -> None:
        try:
            products = get_all_products()
        except sqlite3.Error as error:
            self.log_error("Database error: %s", error)
            self.send_error(500, "Could not read the database")
            return

        # biggest discount first, products without a discount last
        products.sort(key=lambda p: p["discount_percentage"] or 0, reverse=True)

        body = render_page(products).encode("utf-8")
        self.send_content(body, "text/html; charset=utf-8")

    def show_css(self) -> None:
        try:
            body = CSS_PATH.read_bytes()
        except FileNotFoundError:
            self.send_error(404, "main-style.css not found")
            return

        self.send_content(body, "text/css; charset=utf-8")

    def send_content(self, body: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    get_euronics_db.main()
    with ThreadingHTTPServer((HOST, PORT), Handler) as server:
        print(f"Open http://{HOST}:{PORT}  (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped")


if __name__ == "__main__":
    main()
