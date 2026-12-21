# Trading and automated-bot UX pattern

## Pre-trade disclosure
- Clearly label live, paper, backtest and simulation modes.
- Show source and timestamp for quotes, positions and performance.
- Separate realized and unrealized P&L, fees and funding.
- Show order type, quantity, estimated notional and slippage assumptions before submission.

## Risk-first controls
- Daily loss and drawdown limits, position sizing caps and max exposure.
- Visible kill switch / pause all with clear scope and confirmation.
- State transitions for running, paused, error, disconnected and awaiting approval.
- A durable event log showing signals, approvals, orders, fills, rejects and risk-triggered actions.

## Performance integrity
- Label backtest periods and assumptions.
- Do not imply past or simulated results guarantee future returns.
- Make data staleness and exchange connectivity visible.
