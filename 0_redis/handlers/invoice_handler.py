import services


class InvoiceHandler:
    """handlers regarding invoices"""

    def __init__(
        self,
        invoice_service: services.InvoiceService,
        cache_service: services.CacheService,
    ):
        self.invoice_service = invoice_service
        self.cache_service = cache_service

    def get_all(self):
        """get all invoices"""
        invoices = self.invoice_service.get_invoices()
        return [invoice.to_dict() for invoice in invoices]

    def get_invoice(self, invoice_id: int) -> dict:
        """get specific"""
        invoice = self.cache_service.get_invoice(invoice_id)
        if invoice is None:
            invoice = self.invoice_service.get_invoice_by_id(invoice_id)
        self.cache_service.set_invoice(invoice)  # reset ttl

        return invoice.to_dict()

    def get_join(self) -> str:
        """get large table join"""
        join = self.cache_service.get_join()
        if join is None:
            join = self.invoice_service.join_all()
        self.cache_service.set_join(join)  # reset ttl

        return join

    def create_mock_invoices(self, count: int):
        self.invoice_service.insert_mock(count)
        return "OK"

    def set_invoice_total(self, invoice_id: int, total: float):
        """sets the total of an invoice and pushes it to the write-back queue"""
        # Try to get from cache first
        invoice = self.cache_service.get_invoice(invoice_id)

        # If not in cache, get from database
        if not invoice:
            invoice = self.invoice_service.get_invoice_by_id(invoice_id)

        # If it doesn't exist anywhere, it's an error
        if not invoice:
            return "Invoice not found", 404

        # Update the total and save back to cache
        invoice.total = total
        self.cache_service.set_invoice(invoice)

        # Push to queue for worker to update the database
        self.cache_service.push_to_write_back_queue(invoice_id)
        return "OK"
