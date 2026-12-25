"""Frozen authored changes, and independent expected invalidation sets."""
CASES = (
    ("no_change", [], None, ()),
    ("quantity", [{"quantity": 4}], None, ("units","subtotal","tax","decision","report")),
    ("price", [{"unit_price": 80}], None, ("price","subtotal","tax","decision","report")),
    ("tax", [{"tax_rate": 20}], None, ("tax","report")),
    ("limit", [{"limit": 250}], None, ("decision","report")),
    ("note", [{"note": 9}], None, ()),
    ("equal_value_revision", [{"quantity": 3}], None, ("units","subtotal","tax","decision","report")),
    ("aba", [{"quantity": 9},{"quantity": 3}], None, ("units","subtotal","tax","decision","report")),
    ("cancel", [], False, ()),
    ("renew", [], True, ()),
    ("compound", [{"unit_price": 80,"limit": 200,"tax_rate": 12}], None, ("price","subtotal","tax","decision","report")),
)
