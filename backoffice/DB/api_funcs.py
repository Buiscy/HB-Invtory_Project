#!/usr/bin/python3
from product_mcp_server.server.server import list_products
API_URL = "http://localhost:5001/api/v1/products"


def create_prod_id_list():
    products_by_id = {prod["id"]: prod["name"]
                      for prod in list_products()["products"]}
    # use: prod_name = products_by_id.get(item.prod_id, "")
    return products_by_id


if __name__ == "__main__":
    data = list_products()["products"]
    print(data)
    for o in data:
        print(f"{o["id"]} : {o["name"]}")
        for i in o:
            print(f"{i}: {o[i]}")
