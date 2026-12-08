"""Enforce quantities, monetary amounts and employee store assignments.

Revision ID: 0003_integrity_checks
Revises: 0002_audit_log
"""

from alembic import op

revision = "0003_integrity_checks"
down_revision = "0002_audit_log"
branch_labels = None
depends_on = None

_CHECKS = (
    ('products', 'ck_products_price_positive', "price > 0 AND price <> 'NaN'::numeric"),
    ('stocks', 'ck_stocks_quantity_nonnegative', 'quantity >= 0'),
    ('purchases', 'ck_purchases_total_nonnegative', "total_amount >= 0 AND total_amount <> 'NaN'::numeric"),
    ('sales', 'ck_sales_total_nonnegative', "total_amount >= 0 AND total_amount <> 'NaN'::numeric"),
    ('purchase_items', 'ck_purchase_items_quantity_positive', 'quantity > 0'),
    ('purchase_items', 'ck_purchase_items_price_positive', "price > 0 AND price <> 'NaN'::numeric"),
    ('sale_items', 'ck_sale_items_quantity_positive', 'quantity > 0'),
    ('sale_items', 'ck_sale_items_price_positive', "price > 0 AND price <> 'NaN'::numeric"),
    ('users', 'ck_users_employee_store', "role <> 'EMPLOYEE' OR store_id IS NOT NULL"),
)


def upgrade() -> None:
    for table, name, condition in _CHECKS:
        op.create_check_constraint(name, table, condition)


def downgrade() -> None:
    for table, name, _ in reversed(_CHECKS):
        op.drop_constraint(name, table, type_="check")
