\set ON_ERROR_STOP on

BEGIN;
SET LOCAL password_encryption TO 'scram-sha-256';

-- Run after Alembic in the project database, using the database owner.
DO $role$
BEGIN
    IF current_user = 'stationery_client' THEN
        RAISE EXCEPTION 'Apply this script using the database owner';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'stationery_client') THEN
        CREATE ROLE stationery_client NOLOGIN;
    END IF;
END
$role$;

ALTER ROLE stationery_client NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
REVOKE CREATE ON SCHEMA public FROM PUBLIC, stationery_client;
GRANT USAGE ON SCHEMA public TO stationery_client;

REVOKE ALL ON
    public.categories, public.stores, public.suppliers, public.products, public.users,
    public.stocks, public.purchases, public.purchase_items, public.sales, public.sale_items,
    public.audit_log, public.alembic_version
FROM stationery_client;

REVOKE ALL ON public.audit_log FROM PUBLIC;

GRANT SELECT, INSERT, UPDATE ON
    public.categories, public.stores, public.suppliers, public.products, public.users,
    public.stocks, public.purchases, public.sales
TO stationery_client;
GRANT DELETE ON public.categories, public.suppliers TO stationery_client;
GRANT SELECT, INSERT ON public.purchase_items, public.sale_items TO stationery_client;
GRANT INSERT, SELECT (log_id, event_time) ON public.audit_log TO stationery_client;

GRANT USAGE ON SEQUENCE
    public.categories_id_seq, public.stores_id_seq, public.suppliers_id_seq,
    public.products_id_seq, public.users_id_seq, public.stocks_id_seq,
    public.purchases_id_seq, public.purchase_items_id_seq,
    public.sales_id_seq, public.sale_items_id_seq
TO stationery_client;

DO $grants$
DECLARE
    audit_sequence regclass := pg_get_serial_sequence('public.audit_log', 'log_id');
BEGIN
    IF audit_sequence IS NOT NULL THEN
        EXECUTE format('GRANT USAGE ON SEQUENCE %s TO stationery_client', audit_sequence);
    END IF;
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO stationery_client', current_database());
END
$grants$;

COMMIT;
