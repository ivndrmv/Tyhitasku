"""
    Description: Sorts search results by product price and discount
    percentage in ascending or descending order.
    Author: Ivan
"""
def sorteeri_tooted(tooted, sort):
    """Sort a list of products according to the selected sorting option.
    Returns the sorted list based on price or discount percentage.
    """

    # Sort products from lowest to highest price.
    if sort == "price_asc":
        tooted.sort(key=lambda toode: toode["discount_price"])

    # Sort products from highest to lowest price.
    elif sort == "price_desc":
        tooted.sort(key=lambda toode: toode["discount_price"], reverse=True)

    # Sort products from smallest to largest discount.
    elif sort == "discount_asc":
        tooted.sort(key=lambda toode: toode["discount_percentage"] or 0)

    # Sort products from largest to smallest discount.
    elif sort == "discount_desc":
        tooted.sort(key=lambda toode: toode["discount_percentage"] or 0, reverse=True)

    return tooted
