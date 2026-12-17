import logging
import os
import time

import requests
from dotenv import load_dotenv
from sqlalchemy import select

from models import Branch, StockItem

load_dotenv()

API_URL = os.environ.get(
    "PRODUCT_API_URL",
    "http://localhost:5001").rstrip("/")
TIMEOUT = 5
PAGE_SIZE = 100
CACHE_TTL = 300  # seconds
ERRORS = (requests.RequestException, ValueError, KeyError)
log = logging.getLogger(__name__)
_cache = {"data": None, "ts": 0.0}


def fetch_products():
    products = []
    offset = 0
    while True:
        response = requests.get(
            f"{API_URL}/api/v1/products",
            params={"limit": PAGE_SIZE, "offset": offset},
            timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
        batch = data["results"]
        products.extend(batch)
        offset += len(batch)
        if not batch or offset >= data.get("count", offset):
            return products


def get_products_json():
    """Product list, cached"""
    if _cache["data"] is None or time.time() - _cache["ts"] > CACHE_TTL:
        try:
            _cache["data"] = fetch_products()
        except Exception as exc:
            if _cache["data"] is None:
                raise
            log.warning("Product source failed, using cached data (%s)", exc)
        _cache["ts"] = time.time()
    return _cache["data"]


def create_prod_id_list():
    try:
        return {p["id"]: p["name"] for p in get_products_json()}
    except ERRORS as exc:
        log.warning("Could not load product names (%s)", exc)
        return {}


def sync_products(session, prod_ids=None, initial_stock=lambda: 0):

    if prod_ids is None:
        prod_ids = [p["id"] for p in get_products_json()]
    have = {(r.branch_id, r.prod_id) for r in session.execute(
        select(StockItem.branch_id, StockItem.prod_id))}
    added = 0
    for branch_id in session.scalars(select(Branch.id)).all():
        for prod_id in prod_ids:
            if (branch_id, prod_id) not in have:
                session.add(StockItem(branch_id=branch_id, prod_id=prod_id,
                                      stock=initial_stock()))
                added += 1
    return added
