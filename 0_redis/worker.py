import time

import psycopg2
import redis
import services


def main():
    """main worker function"""
    # CLIENTS
    db_conn = psycopg2.connect(
        dbname="chinook",
        user="user",
        password="password",
        host="localhost",
        port="5432",
    )
    redis_client = redis.Redis(host="localhost", port=6379, db=0)

    # SERVICES
    invoice_service = services.InvoiceService(db_conn)
    cache_service = services.CacheService(redis_client)

    print("Worker started...")

    while True:
        invoice_id = cache_service.pop_from_write_back_queue()
        if invoice_id:
            if cache_service.acquire_lock(invoice_id):
                try:
                    invoice = cache_service.get_invoice(invoice_id)
                    if invoice:
                        invoice_service.update_invoice_total(
                            invoice.invoice_id, invoice.total
                        )
                        print(f"Updated invoice {invoice.invoice_id} in the database.")
                finally:
                    cache_service.release_lock(invoice_id)
            else:
                print(
                    f"Could not acquire lock for invoice {invoice_id}. Re-queueing..."
                )
                cache_service.push_to_write_back_queue(invoice_id)

        time.sleep(1)  # sleep for 1 second to avoid busy-waiting


if __name__ == "__main__":
    main()
