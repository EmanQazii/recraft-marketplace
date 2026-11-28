"""Plan engine (section 7). Pure functions over plain data, no database access.

formula: E8 formula grammar. parts: parameter checks and part sizes (3.2). fit: the
FitStrategy interface, RowPackerStrategy and TileGridStrategy (3.3). sourcing: part groups,
listing eligibility and new-purchase pricing (3.4, E9, E12, E13). search: plans over at most
2 sellers with the 3-seller note and the delivery estimate (3.5, E1, E2, O4). plan: costs,
verdict, reasons, cost per unit and the hidden savings (4.1 to 4.3, E6, E10, DB9). naive: the
area baseline used in the evaluation. The plan service (app.services.planner) loads the
inputs from the database; ranking and the plan endpoints arrive in phase 10."""
