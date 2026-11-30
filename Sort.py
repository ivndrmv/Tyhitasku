def sorteeri_tooted(tooted, sort):
    if sort == "price_asc":
        tooted.sort(key=lambda toode: toode["discount_price"])

    elif sort == "price_desc":
        tooted.sort(key=lambda toode: toode["discount_price"], reverse=True)

    elif sort == "discount_asc":
        tooted.sort(key=lambda toode: toode["discount_percentage"] or 0)

    elif sort == "discount_desc":
        tooted.sort(key=lambda toode: toode["discount_percentage"] or 0, reverse=True)

    return tooted