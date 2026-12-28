#!/usr/bin/env python3
"""Turn one phone-confirmed YouCan order into a ZR Express parcel.

Reads the order as JSON on stdin and prints the parcel for review.
Nothing is created unless --send is given. See README.md.
"""
import argparse, difflib, json, os, re, sys, unicodedata, urllib.error, urllib.request, uuid

API = os.environ.get("ZR_API_URL", "https://api.zrexpress.app/api/v1")
PLACEHOLDER_PRICE = 10  # ZR lists 10 DZD where it has no office


class OrderError(Exception):
    pass


def call(method, path, body=None):
    headers = {"Accept": "application/json", "Content-Type": "application/json",
               "User-Agent": "store-parcels/1.0", "X-Tenant": os.environ.get("ZR_TENANT", "")}
    if os.environ.get("ZR_API_KEY"):  # otherwise the network secret adds the header
        headers["X-Api-Key"] = os.environ["ZR_API_KEY"]
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(API + path, data, headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            return json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        raise OrderError(f"ZR refused {path}: {error.code} {error.read().decode()[:600]}")


def search(path):
    items, page = [], 1
    while True:
        result = call("POST", path, {"pageSize": 1000, "pageNumber": page})
        items += result["items"]
        if not result.get("hasNext"):
            return items
        page += 1


def norm(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(c))
    text = text.lower().replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"[^a-z0-9\u0621-\u064a]", "", re.sub(r"(^|\s)ال", " ", text))


def phone(raw):
    digits = re.sub(r"\D", "", raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
    digits = re.sub(r"^(00213|213|0)0?", "", digits)
    if not re.fullmatch(r"[567]\d{8}|[234]\d{7}", digits):
        raise OrderError(f"phone number is not a valid Algerian number: {raw}")
    return "+213" + digits


def names(place):
    return {norm(place["name"]), norm(place["nameArabic"])}


def find_place(territories, wilaya_text, commune_text):
    """Match the checkout's wilaya option and typed commune to ZR territories."""
    wilayas = [t for t in territories if t["level"] == "wilaya"]
    label = wilaya_text.split(":")[0].strip()
    number = re.match(r"(\d+)\s*-", label)
    if number:
        wilaya = next((w for w in wilayas if w["code"] == int(number[1])), None)
    else:  # one of the 11 new wilayas: ZR still files it as a commune of the old one
        seat = [t for t in territories if t["level"] == "commune" and norm(label) in names(t)]
        wilaya = next((w for w in wilayas if len(seat) == 1 and w["id"] == seat[0]["parentId"]), None)
    if not wilaya:
        raise OrderError(f"ZR Express does not list this wilaya: {label}")
    communes = [t for t in territories if t["level"] == "commune" and t["parentId"] == wilaya["id"]]
    found = [c for c in communes if norm(commune_text) in names(c)]
    if len(found) != 1:
        lookup = {n: c for c in communes for n in names(c)}
        close = difflib.get_close_matches(norm(commune_text), lookup, 5, 0.5)
        hint = "، ".join(dict.fromkeys(lookup[n]["nameArabic"] for n in close)) or "no close match"
        raise OrderError(f"commune '{commune_text}' not matched in {wilaya['nameArabic']}. Close: {hint}")
    return wilaya, found[0]


def delivery_price(rates, wilaya, commune, kind):
    by_id = {r["toTerritoryId"]: r for r in rates}
    rate = by_id.get(commune["id"]) or by_id.get(wilaya["id"])
    price = next((p["price"] for p in (rate or {}).get("deliveryPrices", []) if p["deliveryType"] == kind), 0)
    if price <= PLACEHOLDER_PRICE:
        raise OrderError(f"ZR has no '{kind}' price for {wilaya['nameArabic']}")
    return price


def find_hub(hubs, wilaya, hub_id):
    offices = [h for h in hubs if h["isPickupPoint"] and h["address"]["cityTerritoryId"] == wilaya["id"]]
    chosen = [h for h in offices if h["id"] == hub_id] if hub_id else offices
    if len(chosen) != 1:
        listing = "\n".join(f"  {h['id']}  {h['name']}" for h in offices) or "  none"
        raise OrderError(f"choose the office with \"hub_id\". Offices in {wilaya['nameArabic']}:\n{listing}")
    return chosen[0]


def build(order, territories, rates, hubs):
    missing = [k for k in ("ref", "name", "phone", "wilaya", "commune", "address", "product",
                           "unit_price", "quantity", "delivery") if not order.get(k)]
    if missing:
        raise OrderError("missing: " + ", ".join(missing))
    if order["delivery"] not in ("home", "pickup-point"):
        raise OrderError("delivery must be 'home' or 'pickup-point'")
    quantity = order["quantity"]
    if not isinstance(quantity, int) or quantity < 1:
        raise OrderError("quantity must be a whole number, 1 or more")
    wilaya, commune = find_place(territories, order["wilaya"], order["commune"])
    fee = delivery_price(rates, wilaya, commune, order["delivery"])
    products = order["unit_price"] * quantity
    amount = products + fee
    if amount > 150000:
        raise OrderError("ZR does not accept more than 150000 DZD in one parcel")
    gift = f" + {order['gift']}" if order.get("gift") else ""
    reference = f"SH-{order['ref']}"
    parcel = {
        "customer": {"customerId": str(uuid.uuid5(uuid.NAMESPACE_URL, reference)),
                     "name": order["name"].strip(), "phone": {"number1": phone(order["phone"])}},
        "deliveryAddress": {"street": order["address"], "city": wilaya["name"], "district": commune["name"],
                            "postalCode": commune["postalCode"], "country": "algeria",
                            "cityTerritoryId": wilaya["id"], "districtTerritoryId": commune["id"]},
        "orderedProducts": [{"productName": order["product"], "unitPrice": order["unit_price"],
                             "quantity": quantity, "stockType": "none"}],
        "amount": amount,  # collected from the customer, delivery included
        "description": f"{order['product']} x{quantity}{gift}"[:250],
        "deliveryType": order["delivery"],
        "externalId": reference,  # ZR requires it to be unique, so an order cannot be sent twice
    }
    office = None
    if order["delivery"] == "pickup-point":
        hub = find_hub(hubs, wilaya, order.get("hub_id"))
        parcel["hubId"], office = hub["id"], hub["name"]
    summary = {"ref": reference, "wilaya": wilaya["nameArabic"], "commune": commune["nameArabic"],
               "office": office, "products": products, "delivery": fee, "customer_pays": amount}
    return parcel, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send", action="store_true", help="create the parcel at ZR Express")
    args = parser.parse_args()
    order = json.load(sys.stdin)
    if not os.environ.get("ZR_TENANT"):
        raise OrderError("set ZR_TENANT")
    hubs = search("/hubs/search") if order.get("delivery") == "pickup-point" else []
    parcel, summary = build(order, search("/territories/search"),
                            call("GET", "/delivery-pricing/rates")["rates"], hubs)
    print(json.dumps({"summary": summary, "parcel": parcel}, ensure_ascii=False, indent=2))
    if args.send:
        print("created:", call("POST", "/parcels", parcel).get("id"))
    else:
        print("REVIEW ONLY: nothing was sent.")


if __name__ == "__main__":
    try:
        main()
    except OrderError as error:
        sys.exit(f"STOPPED: {error}")
