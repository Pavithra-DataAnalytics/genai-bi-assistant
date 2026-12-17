# Metric Definitions

## Profit Margin
Profit margin is total profit divided by total sales, shown as a percentage.
Formula: SUM(profit) * 100.0 / SUM(sales).
The company-wide profit margin in the Superstore sample data is about 12.47%.

## Order Line
Each row in the data is an order line: one product within one order.
One order can contain several order lines, so the number of rows is not the number of orders.

## Discount Band
Discounts are grouped into four bands: No discount, 1-20%, 21-40%, and Above 40%.
The discount column stores a decimal, so 0.2 means a 20% discount.

## Loss-Making Order Line
An order line is loss-making when its profit is below zero.
