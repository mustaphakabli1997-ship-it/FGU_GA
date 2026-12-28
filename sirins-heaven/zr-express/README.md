# ZR Express parcels

`zr_parcel.py` turns one order that was confirmed by phone into a ZR Express parcel.
Without `--send` it only prints the parcel. With `--send` it creates it in ZR's first
state (`commande_recue`); it still has to be marked ready to dispatch in ZR.

- `ZR_TENANT`: the account's tenant ID.
- The API key is a network secret for `api.zrexpress.app`, header `X-Api-Key`.
  Outside that setup, put it in `ZR_API_KEY`. Never commit either value or any customer's order.

Order on stdin:

```json
{"ref": "001", "name": "...", "phone": "0550...", "wilaya": "16 - الجزائر", "commune": "باب الزوار",
 "address": "...", "product": "باك العناية المتكاملة", "unit_price": 4000, "quantity": 1,
 "delivery": "home", "gift": "optional", "hub_id": "office, for pickup-point"}
```

The amount collected is products plus ZR's current delivery price. The script stops on an
unknown commune, a bad phone number, a wilaya ZR does not list, or a missing price.
The reference `SH-<ref>` is unique at ZR, which is meant to stop an order being sent twice.
