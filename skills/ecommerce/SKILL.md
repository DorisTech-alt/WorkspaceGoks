---
name: ecommerce
description: Design and build online store features: catalog, cart, checkout, payments (Stripe, Paystack, Flutterwave), orders and webhooks.
enabled: true
---

Core tables: products, variants, inventory, customers, carts, orders, order_items, payments.

Rules
- Store money as integers in the smallest unit (kobo, cents) plus a currency code. Never floats.
- The server computes prices and totals from the database. Never trust a price sent by the client.
- Create the order first with status pending, start the payment with the order id as the reference, and mark it paid only from a verified webhook or a server-side verify call. A browser redirect proves nothing.
- Verify webhook signatures: Stripe uses the Stripe-Signature header with the endpoint secret, Paystack uses an HMAC SHA512 of the raw body in x-paystack-signature. Make handlers idempotent by storing event ids, because providers retry.
- Reduce stock inside a transaction and guard against overselling with `update ... set stock = stock - $qty where id = $id and stock >= $qty`.
- Order status flow: pending, paid, fulfilled, then refunded or cancelled.
- Keep card data off your servers: use the provider's hosted checkout or payment elements.

Before launch
- Shipping and tax rules, email receipts, a refund path, an admin audit log.
- Test keys and live keys in separate environment variables.
