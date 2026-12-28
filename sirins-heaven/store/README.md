# Order form (YouCan)

`order-form.js` turns the YouCan order form into separate wilaya and commune lists, with the delivery
choice, delivery price and total underneath. The original YouCan fields still send the order.

Install: paste all of `order-form-youcan.txt` in the YouCan dashboard, Online settings → CSS/JavaScript, footer box, and save.
Remove: delete that block; the plain YouCan form comes back.

- Prices come from the options of the `wilaya` checkout field. Change them there; keep the text shape `16 - الجزائر: للدار 600، للمكتب 360 دج`.
- The checkout field `delivery_type` records للدار / للمكتب / يتأكد بالهاتف.
- YouCan's own order total does not include delivery.
- After editing `order-form.js`, copy it again between the `<script>` tags of the txt file.
