# Wallet and money-transfer UX pattern

## Required checkpoints
1. Identify recipient with a confirmation-friendly name and masked account details.
2. Enter amount and currency; show minimum, maximum and available balance.
3. Disclose fees, exchange rate, estimated arrival and total debit.
4. Review the recipient and amount in a distinct confirmation step.
5. Apply authentication appropriate to risk and account policy.
6. Show a durable receipt and status: pending, processing, completed, failed or reversed.

## Safety rules
- Never imply that a transfer is reversible if it is not.
- Prevent double submission with server-side idempotency keys.
- Treat client UI as untrusted; validate balance, recipient, limits and permissions on the server.
- Do not reveal full account or card numbers in history or support screens.
