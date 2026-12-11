#!/usr/bin/python3
import requests
API_URL = "http://localhost:5001/api/v1/products"


def get_products_json():
    """fetch product list from hb api
    """
    items: list[dict] = []
    offset = 0
    limit = 20

    while True:
        r = requests.get(
            API_URL,
            params={
                "limit": limit,
                "offset": offset},
            timeout=10)
        r.raise_for_status()
        body = r.json()

        batch = body.get("results", [])
        items.extend(batch)

        offset += len(batch)
        if not batch or offset >= body.get("count", offset):
            break

    return items


def create_prod_id_list():
    products_by_id = {prod["id"]: prod["name"]
                      for prod in get_products_json()}
    # use: prod_name = products_by_id.get(item.prod_id, "")
    return products_by_id


if __name__ == "__main__":
    data = get_products_json()
    for o in data:
        print(f"{o["id"]} : {o["name"]}")
        for i in o:
            print(f"{i}: {o[i]}")
