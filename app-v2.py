import sqlite3
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from Otsing import otsi_tooteid
from Sort import sorteeri_tooted

BASE_DIR = Path(__file__).resolve().parent
WEBSITE = "https://www.euronics.ee"
HOST = "127.0.0.1"
PORT = 5000


def results_css():
    # Prefer the stylesheet from the newer server; otherwise use the actual project files.
    folder = BASE_DIR / "static"
    if (folder / "main-style.css").is_file():
        return "main-style.css"
    for file in sorted(folder.glob("*.css")):
        css = file.read_text(encoding="utf-8-sig", errors="replace")
        if ".product-row" in css and ".product-list" in css:
            return file.name
    return "style-alam-leht.css"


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
    img_url = escape(urljoin(WEBSITE, product["image_link"] or ""))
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

    return f"""
    <!doctype html>
    <html lang="et">
        <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <link rel="stylesheet" href="/static/{results_css()}" />
            <title>Otsingutulemused</title>
        </head>
        <body>
            <div class="page">
            <header class="site-header">
                <a class="logo" href="/">
                <img src="/Images/wallet-128-roheline.png" alt="" />
                <span>tühitasku</span>
                </a>

                <form
                class="search-bar search-bar--compact"
                action="/search"
                method="GET"
                >
                <div class="search-field">
                    <img src="/Images/search-icon.svg" alt="" class="search-icon" />

                    <input type="text" name="query" aria-label="Otsing" value="{escape(otsing)}" />
                </div>
                <button type="submit">Otsi soodukaid</button>
                </form>
            </header>

            <main class="results">
                <div class="results-head">
                <div>
                    <h1><a href="/products">Kõik tooted</a></h1>
                    <p>Leiti {count} {count_word} 1 poest</p>
                </div>
                </div>

                <div class="product-list-wrapper">
                <div class="product-list-head">
                    <div>Toode ja pood</div>
                    <div>Hind</div>
                    <div>Soodustus</div>
                    <div>
                        <form action="/search" method="GET">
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
                <a class="logo" href="/">
                <img src="/Images/wallet-128-valge.png" alt="" />
                <span>tühitasku</span>
                </a>
                <p class="slogan">Vähem kulutamist. Rohkem leidmist.</p>
            </div>

            <nav>
                <a href="/templates/Meist-leht.html">Meist</a>
                <a href="/templates/Kontakt-leht.html">Kontakt</a>
                <a href="/templates/Kasutustingimused-leht.html">Kasutustingimused</a>
            </nav>

            <p class="copyright">
                &copy; 2026 Tühitasku. Kõik õigused on KINDLASTI kaitstud.
            </p>
            </footer>
        </body>
    </html>
    """


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        aadress = urlparse(self.path)
        path = unquote(aadress.path)
        parameetrid = parse_qs(aadress.query)
        otsing = parameetrid.get("query", parameetrid.get("q", [""]))[0].strip()
        sort = parameetrid.get("sort", [""])[0]

        if path in (
            "/search",
            "/products",
            "/otsingu-leht.html",
            "/templates/otsingu-leht.html",
        ):
            self.show_products(otsing, sort)
        elif path == "/":
            main = BASE_DIR / "templates" / "MainV2-leht.html"
            if not main.is_file():
                main = BASE_DIR / "templates" / "Main-leht.html"
            if otsing or not main.is_file():
                self.show_products(otsing, sort)
            else:
                self.show_html(main)
        elif path in (
            "/script.js",
            "/static/script.js",
            "/templates/script.js",
            "/templates/static/script.js",
        ):
            script = BASE_DIR / "script.js"
            if not script.is_file():
                script = BASE_DIR / "static" / "script.js"
            self.show_file(script)
        elif path.startswith(
            ("/static/", "/Images/", "/templates/static/", "/templates/Images/")
        ):
            relative = path.lstrip("/")
            if relative.startswith("templates/"):
                relative = relative[len("templates/") :]
            self.show_file(BASE_DIR / relative)
        elif path.removeprefix("/templates/").lstrip("/") in (
            "Main-leht.html",
            "MainV2-leht.html",
            "Meist-leht.html",
            "Kontakt-leht.html",
            "Kasutustingimused-leht.html",
        ):
            self.show_html(BASE_DIR / "templates" / Path(path).name)
        elif path.endswith(".css") and Path(path).name == path.removeprefix(
            "/templates/"
        ).lstrip("/"):
            self.show_file(BASE_DIR / "static" / Path(path).name)
        else:
            self.send_error(404)

    def show_html(self, file):
        if not file.is_file():
            self.send_error(404)
            return

        # BeautifulSoup is already a dependency of the Euronics scraper.
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(file.read_text(encoding="utf-8-sig"), "html.parser")
        if soup.head:
            base = soup.find("base")
            if base is None:
                soup.head.insert(0, soup.new_tag("base", href="/templates/"))
            else:
                base["href"] = "/templates/"

        css_name = {
            "MainV2-leht.html": "style-mainv2-leht.css",
            "Main-leht.html": "style-main-leht.css",
        }.get(file.name, "style-alam-leht.css")
        for link in soup.find_all("link", rel="stylesheet"):
            href = link.get("href", "")
            url = urlparse(href)
            if url.scheme or url.netloc:
                continue
            name = Path(url.path).name
            if (BASE_DIR / "static" / name).is_file():
                link["href"] = "/static/" + name
            elif name in ("style.css", "main-style.css"):
                link["href"] = "/static/" + css_name

        if file.name in ("Main-leht.html", "MainV2-leht.html"):
            search = soup.select_one(
                '.search-bar input:not([type="hidden"]), input[type="search"], input[name="query"], input[name="q"]'
            )
            form = None
            if search is not None:
                form = search.find_parent("form")
                if form is None:
                    form = search.find_parent(class_="search-bar")
                    if form is not None:
                        form.name = "form"
                    else:
                        form = soup.new_tag("form", attrs={"class": "search-bar"})
                        search.wrap(form)
                form["action"] = "/search"
                form["method"] = "get"
                search["name"] = "query"
                button = form.find("button")
                if button is not None:
                    button["type"] = "submit"
                    button.attrs.pop("formaction", None)
                elif not form.select_one('input[type="submit"]'):
                    button = soup.new_tag("button", type="submit")
                    button.string = "Otsi soodukaid"
                    form.append(button)
            elif soup.body:
                # Provide a working form if the template uses an unknown structure.
                soup.body.insert(
                    0,
                    BeautifulSoup(
                        '<form class="search-bar" action="/search" method="get"><input name="query" placeholder="Mida soovid soodsamalt leida?"><button type="submit">Otsi soodukaid</button></form>',
                        "html.parser",
                    ),
                )

        self.send_content(str(soup).encode("utf-8"), "text/html; charset=utf-8")

    def show_file(self, file):
        if file.name in ("main-style.css", "style.css") and not file.is_file():
            file = BASE_DIR / "static" / results_css()
        file = file.resolve()
        if not file.is_relative_to(BASE_DIR) or not file.is_file():
            self.send_error(404)
            return
        if file.suffix.lower() not in (
            ".css",
            ".js",
            ".png",
            ".jpg",
            ".jpeg",
            ".svg",
            ".webp",
            ".ico",
            ".gif",
            ".woff",
            ".woff2",
        ):
            self.send_error(404)
            return
        self.send_content(
            file.read_bytes(), guess_type(str(file))[0] or "application/octet-stream"
        )

    def show_products(self, otsing, sort):
        try:
            products = otsi_tooteid(otsing)
        except sqlite3.Error as error:
            self.log_error("Database error: %s", error)
            self.send_error(
                500, "Could not read the database. Check euronics/euronics.db."
            )
            return
        products = sorteeri_tooted(products, sort or "discount_desc")
        body = render_page(products, otsing, sort).encode("utf-8")
        self.send_content(body, "text/html; charset=utf-8")

    def send_content(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), Handler) as server:
        print(f"Open http://{HOST}:{PORT} (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Server stopped")