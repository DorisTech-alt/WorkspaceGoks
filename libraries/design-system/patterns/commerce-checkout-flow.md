# E-commerce checkout UX pattern

## Recommended sequence
1. Cart review: product, quantity, variant, availability, subtotal.
2. Delivery: address, delivery speed, date or estimate with its source.
3. Payment: provider-hosted or tokenized payment method; never collect raw card data into application logs.
4. Review: item total, delivery, tax, fees, discounts and final amount.
5. Confirmation: unique order reference, next step, receipt and support path.

## Design rules
- Keep the user’s progress visible and allow safe editing of earlier steps.
- Show validation beside the field and preserve entered information after recoverable errors.
- Do not preselect optional add-ons or hide recurring charges.
- Make stock and delivery statements truthful and time-bounded.
- The final amount must be calculated by the server and match the payment request.
