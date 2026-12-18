import unittest
from pathlib import Path
from reconcile import read_sources, reconcile

class CustomerMasterTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(read_sources(Path(__file__).resolve().parent))
        self.master, self.lineage, self.issues = reconcile(self.rows)

    def test_totals_and_no_lost_records(self):
        self.assertEqual((len(self.rows), len(self.lineage), len(self.master)), (14, 7, 4))
        ids = {(x[0], x[1]) for x in self.lineage}
        blocked = {(x[0], x[1]) for x in self.issues if x[2] == "BLOCK"}
        self.assertFalse(ids & blocked)
        self.assertEqual(ids | blocked, {(x[0], x[1]) for x in self.rows})

    def test_case_insensitive_match_and_city_normalization(self):
        asha = next(x for x in self.master if x[2] == "asha@example.test")
        self.assertEqual(asha[3:], ("Bengaluru", "crm"))
        self.assertEqual(sum(x[2] == asha[0] for x in self.lineage), 2)

    def test_conflict_uses_crm_and_keeps_exception(self):
        vivek = next(x for x in self.master if x[2] == "vivek@example.test")
        self.assertEqual(vivek[3:], ("Mysuru", "crm"))
        self.assertTrue(any(i[2] == "REVIEW" and i[4] == vivek[0] for i in self.issues))

    def test_billing_fills_missing_crm_city(self):
        ravi = next(x for x in self.master if x[2] == "ravi@example.test")
        self.assertEqual(ravi[3:], ("Chennai", "billing"))

    def test_ambiguous_group_never_merged(self):
        self.assertFalse(any(x[2] in {"team@example.test", "ira@example.test"} for x in self.master))

if __name__ == "__main__":
    unittest.main()
