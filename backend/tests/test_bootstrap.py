import tempfile
import unittest
from pathlib import Path

from adapters.payments.simulated_payment_gateway import (
    SimulatedPaymentGateway,
)
from main import build_application
from domain.payments.payment_status import PaymentStatus


class BootstrapTests(unittest.TestCase):
    def test_application_wires_real_sqlite_and_simulated_gateway(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "gift_cards.sqlite3"
            application = build_application(database_path)

            self.assertTrue(application.is_ready())
            self.assertTrue(database_path.is_file())
            gateway = application.payment_gateway
            reference = gateway.start_payment("attempt-1", 10_000)
            self.assertEqual(gateway.get_status(reference), PaymentStatus.PENDING)

    def test_application_reports_unavailable_sqlite(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "missing" / "gift_cards.sqlite3"
            self.assertFalse(build_application(database_path).is_ready())


    def test_application_reports_an_invalid_database(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "gift_cards.sqlite3"
            database_path.write_text("invalid database", encoding="utf-8")
            self.assertFalse(build_application(database_path).is_ready())


class SimulatedPaymentGatewayTests(unittest.TestCase):
    def test_gateway_outcome_can_be_configured_for_tests(self):
        for status in (PaymentStatus.SUCCEEDED, PaymentStatus.FAILED):
            with self.subTest(status=status):
                gateway = SimulatedPaymentGateway(status=status)
                reference = gateway.start_payment("attempt-1", 10_000)
                self.assertEqual(gateway.get_status(reference), status)

    def test_same_attempt_keeps_its_gateway_reference(self):
        gateway = SimulatedPaymentGateway()
        reference = gateway.start_payment("attempt-1", 10_000)

        self.assertEqual(gateway.start_payment("attempt-1", 10_000), reference)
        with self.assertRaises(ValueError):
            gateway.start_payment("attempt-1", 20_000)
