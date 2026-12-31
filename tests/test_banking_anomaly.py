import unittest

from core.banking_anomaly import (
    analyze_transaction,
    analyze_login
)


class TestBankingAnomaly(unittest.TestCase):

    def setUp(self):
        self.transaction = {
            "amount": 1000,
            "average_amount": 1000,
            "new_beneficiary": False,
            "unusual_location": False,
            "transactions_last_hour": 1
        }

        self.login = {
            "failed_attempts": 0,
            "new_device": False,
            "unusual_location": False,
            "mfa_enabled": True
        }

    def tx(self, **changes):
        return analyze_transaction({
            **self.transaction, **changes
        })

    def auth(self, **changes):
        return analyze_login({
            **self.login, **changes
        })

    def test_normal_transaction(self):
        self.assertEqual(self.tx()["risk_score"], 0)

    def test_high_amount(self):
        self.assertEqual(self.tx(amount=5000)["risk_score"], 40)

    def test_new_beneficiary(self):
        self.assertEqual(
            self.tx(new_beneficiary=True)["risk_score"], 20
        )

    def test_transaction_location(self):
        self.assertEqual(
            self.tx(unusual_location=True)["risk_score"], 30
        )

    def test_frequency(self):
        self.assertEqual(
            self.tx(transactions_last_hour=10)["risk_score"], 35
        )

    def test_transaction_critical(self):
        result = self.tx(
            amount=10000,
            new_beneficiary=True,
            unusual_location=True
        )
        self.assertEqual(result["risk_level"], "CRITICAL")

    def test_invalid_amount(self):
        with self.assertRaises(ValueError):
            self.tx(amount=-1)

    def test_invalid_average(self):
        with self.assertRaises(ValueError):
            self.tx(average_amount=0)

    def test_invalid_transaction(self):
        with self.assertRaises(ValueError):
            analyze_transaction({})

    def test_invalid_boolean(self):
        with self.assertRaises(TypeError):
            self.tx(new_beneficiary="yes")

    def test_normal_login(self):
        self.assertEqual(self.auth()["risk_score"], 0)

    def test_failed_login(self):
        self.assertEqual(
            self.auth(failed_attempts=5)["risk_score"], 40
        )

    def test_new_device(self):
        self.assertEqual(
            self.auth(new_device=True)["risk_score"], 20
        )

    def test_login_location(self):
        self.assertEqual(
            self.auth(unusual_location=True)["risk_score"], 30
        )

    def test_mfa_disabled(self):
        self.assertEqual(
            self.auth(mfa_enabled=False)["risk_score"], 35
        )

    def test_critical_login(self):
        result = self.auth(
            failed_attempts=10,
            new_device=True,
            unusual_location=True,
            mfa_enabled=False
        )
        self.assertEqual(result["risk_score"], 100)

    def test_negative_attempts(self):
        with self.assertRaises(ValueError):
            self.auth(failed_attempts=-1)

    def test_invalid_login(self):
        with self.assertRaises(ValueError):
            analyze_login({})

    def test_simulation(self):
        self.assertTrue(self.tx()["simulation_only"])

    def test_no_execution(self):
        self.assertFalse(self.tx()["transaction_execution"])


if __name__ == "__main__":
    unittest.main()
