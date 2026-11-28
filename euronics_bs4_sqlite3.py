import sqlite3
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from bs4.element import ResultSet, Tag

ProductInfo = dict[str, list[str]]


def create_folder(folder_path: str = "euronics/") -> None:
    folder = Path(folder_path)
    folder.mkdir(parents=True, exist_ok=True)


def connect_to_db(
    file_name: str = "euronics.db", folder_path: str = "euronics/"
) -> None:
    conn = sqlite3.connect(f"{folder_path}{file_name}")
    return conn


def get_soup(
    url: str,
) -> BeautifulSoup:
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return BeautifulSoup(response.text, "lxml")


def get_links_and_category_names(url: str) -> tuple[list[str], list[str]]:
    offers_soup = get_soup(url)
    box = offers_soup.find("ul", class_="categories__list")

    links = [
        link["href"] for link in box.find_all("a", class_="category__link", href=True)
    ]

    category_names = [
        name.get_text(strip=True).replace(" ", "_")
        for name in box.find_all("div", class_="category-name")
    ]

    return links, category_names


def get_products(url: str) -> ResultSet[Tag]:
    category_soup = get_soup(url)
    category_box = category_soup.find("section", class_="product-card__list")
    return category_box.find_all("article", class_="product-card")


def extract_product_info(
    product: Tag,
    category_names: list[str],
    cur: sqlite3,
    i: int,
) -> None:
    name = product.find("span", class_="product-card__title").get_text(strip=True)
    image_link = product.find("img", class_="product-card__image")["src"]
    product_link = product.find("a", class_="product_name")["href"]
    discount_price = product.select_one(".price br").next_sibling.strip()

    try:
        discount_price_cents = product.select_one(".price span.cp").get_text(strip=True)
        discount_price += discount_price_cents
    except AttributeError:
        pass

    discount_price = discount_price.split()[0]

    try:
        regular_price = (
            product.find("div", class_="discount__old")
            .get_text(strip=True)
            .split(":")[1]
            .split()[0]
        )

        discount_price_float = float(discount_price)
        regular_price_float = float(regular_price)

        discount_percentage = round(
            ((regular_price_float - discount_price_float) / regular_price_float) * 100,
            1,
        )

    except (AttributeError, IndexError):
        discount_percentage = None
        regular_price = None

    cur.execute(
        f"""
    INSERT INTO {category_names[i]}
    (name, product_link, image_link, regular_price,
     discount_price, discount_percentage)
    VALUES (:name, :product_link, :image_link, :regular_price,
            :discount_price, :discount_percentage);
    """,
        {
            "name": name,
            "product_link": product_link,
            "image_link": image_link,
            "regular_price": regular_price,
            "discount_price": discount_price,
            "discount_percentage": discount_percentage,
        },
    )
    # conn.commit()


def create_db_table(category_name: str, cur: sqlite3) -> None:
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {category_name} (
            ID INTEGER PRIMARY KEY,
            name TEXT,
            product_link TEXT,
            image_link TEXT,
            regular_price REAL,
            discount_price REAL,
            discount_percentage REAL
        );
    """)


def main(
    links: list[str],
    category_names: list[str],
    max_page_param: str = "&page=100",
) -> None:
    # ! fix hardcore stuff
    db_path = Path("euronics/euronics.db")

    if db_path.exists():
        print("Database already exists!")
        return

    create_folder()
    conn = connect_to_db()
    cur = conn.cursor()

    for i, category_url in enumerate(links):
        products = get_products(category_url + max_page_param)
        for product in products:
            create_db_table(category_names[i], cur)
            extract_product_info(product, category_names, cur, i)
            conn.commit()
    cur.close()
    conn.close()


if __name__ == "__main__":
    website = "https://www.euronics.ee"
    offers_path = "/pakkumised"
    links, category_names = get_links_and_category_names(website + offers_path)
    max_page_param = "&page=100"
    main(links, category_names)
