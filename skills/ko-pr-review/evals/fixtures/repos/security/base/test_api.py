import json
import unittest

import api

ANN = {"id": "ann", "tenant": "t1"}


class ApiTest(unittest.TestCase):
    def test_import_then_read(self):
        api.import_note(ANN, json.dumps({"id": "n1", "title": "Plan"}))
        self.assertEqual(api.get_note(ANN, "n1")[0], 200)


if __name__ == "__main__":
    unittest.main()
