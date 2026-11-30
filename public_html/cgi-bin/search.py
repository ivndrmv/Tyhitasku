#!/home/kutsei/.venv/bin/python3
import os
import sqlite3
import sys
from html import escape
from urllib.parse import parse_qs, urljoin

from otsing import otsi_tooteid
from sort import sorteeri_tooted

WEBSITE = "https://www.euronics.ee"
CSS = "/~kutsei/static/css/style.css"


def euro(value) -> str:
    """29.9 -> '29,90 €'"""
    try:
        return f"{float(value):.2f} €".replace(".", ",")
    except (TypeError, ValueError):
        return f"{value} €" if value else "–"


def render_row(product: dict) -> str:
    name = escape(str(product["name"] or ""))
    img_url = escape(urljoin(WEBSITE, product["image_link"] or ""))
    category = escape(product["category"])
    url = escape(product["url"])
    discount_price = escape(euro(product["discount_price"]))

    regular_price = ""
    if product["regular_price"] is not None:
        regular_price = f"<del>{escape(euro(product['regular_price']))}</del>"

    if product["discount_percentage"]:
        discount = f"{round(product['discount_percentage'])}%"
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
                {regular_price}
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


def render_page(products: list[dict], otsing="", sort="discount_desc") -> str:
    rows = "".join(render_row(product) for product in products)
    count = len(products)
    count_word = "pakkumine" if count == 1 else "pakkumist"
    count_shop = "0" if count == 0 else "1"
    search_words = f'Tulemused otsingule "{otsing}"'
    if otsing == "":
        search_words = "Kõik tooded"

    return f"""<!doctype html>
    <html lang="et">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <link rel="icon" href="/~kutsei/static/images/wallet-128-roheline.png">
            <link rel="stylesheet" href="{CSS}" />
            <title>Otsingutulemused</title>
        </head>
        <body>
            <div class="page">
            <header class="site-header">
                <a class="logo" href="/~kutsei/index.html">
                <img src="/~kutsei/static/images/wallet-128-roheline.png" alt="" />
                <span>tühitasku</span>
                </a>

                <form
                class="search-bar search-bar--compact"
                action="/~kutsei/cgi-bin/search.py"
                method="GET"
                >
                <div class="search-field">
                    <img src="/~kutsei/static/images/search-icon.svg" alt="" class="search-icon" />

                    <input type="text" name="query" aria-label="Otsing" value="{escape(otsing)}" />
                </div>
                <button type="submit">Otsi soodukaid</button>
                </form>
            </header>

            <main class="results">
                <div class="results-head">
                    <h1>{search_words}</h1>
                    <div id="list-header-wrapper">
                        <p>Leiti {count} {count_word} {count_shop} poest</p>
                        <p><a href="/~kutsei/cgi-bin/search.py">Näita kõik tooted</a></p>
                    </div>
                </div>

                <div class="product-list-wrapper">
                <div class="product-list-head">
                    <div>Toode ja pood</div>
                    <div>Hind</div>
                    <div>Soodustus</div>
                    <div>
                        <form action="/~kutsei/cgi-bin/search.py" method="GET">
                        <input type="hidden" name="query" value="{escape(otsing)}">
                        <select class="sort-menu" name="sort" onchange="this.form.submit()">
                            <option value="" disabled {"selected" if sort == "" else ""}>Sorteeri</option>
                            <option value="price_desc" {"selected" if sort == "price_desc" else ""}>Hind kahanevalt</option>
                            <option value="price_asc" {"selected" if sort == "price_asc" else ""}>Hind kasvavalt</option>
                            <option value="discount_desc" {"selected" if sort == "discount_desc" else ""}>Suurem allahindlus</option>
                            <option value="discount_asc" {"selected" if sort == "discount_asc" else ""}>Väiksem allahindlus</option>
                        </select>
                    </form>
                </div>
            </div>

                <ul class="product-list">
                    {rows or "<li id='nothing-found'>Pakkumisi ei leitud.</li>"}
                </ul>
                </div>
            </main>
            </div>

            <footer>
            <div class="footer-brand">
                <a class="logo" href="/~kutsei/index.html">
                <img src="/~kutsei/static/images/wallet-128-valge.png" alt="" />
                <span>tühitasku</span>
                </a>
                <p class="slogan">Vähem kulutamist. Rohkem leidmist.</p>
            </div>

            <nav>
                <a href="/~kutsei/about.html">Meist</a>
                <a href="/~kutsei/contact.html">Kontakt</a>
                <a href="/~kutsei/terms.html">Kasutustingimused</a>
            </nav>

            <p class="copyright">
                &copy; 2026 Tühitasku. Kõik õigused on KINDLASTI kaitstud.
            </p>
            </footer>
        </body>
    </html>
    """


def send(body: str, status="200 OK"):
    sys.stdout.buffer.write(
        f"Status: {status}\r\nContent-Type: text/html; charset=utf-8\r\n\r\n".encode()
    )
    sys.stdout.buffer.write(body.encode("utf-8"))


def main():
    parameetrid = parse_qs(os.environ.get("QUERY_STRING", ""))
    otsing = parameetrid.get("query", [""])[0].strip()
    sort = parameetrid.get("sort", [""])[0]

    try:
        products = otsi_tooteid(otsing)
    except sqlite3.Error as error:
        print(f"Database error: {error}", file=sys.stderr)
        send("<h1>Andmebaasi lugemine ebaõnnestus.</h1>", "500 Internal Server Error")
        return

    products = sorteeri_tooted(products, sort or "discount_desc")
    send(render_page(products, otsing, sort))


if __name__ == "__main__":
    main()
