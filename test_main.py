import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import main as ewaste


def sample_item(item_id="WST1000", name="Old Laptop", category="Recyclable",
                weight=3.0, fee=100.0, status="Stored", date_added="2026-01-01"):
    return {
        "id": item_id,
        "device_name": name,
        "category": category,
        "weight": weight,
        "fee_per_kg": fee,
        "status": status,
        "date_added": date_added,
    }


class EwasteBase(unittest.TestCase):
    def setUp(self):
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def call(self, func, *inputs, items=None):
        if items is not None:
            ewaste.waste_items = [dict(i) for i in items]
        out = io.StringIO()
        with patch("builtins.input", side_effect=list(inputs)):
            with contextlib.redirect_stdout(out):
                func()
        return out.getvalue()


class PersistenceTests(EwasteBase):
    def test_load_missing_file_gives_empty_list(self):
        ewaste.waste_items = [sample_item()]
        ewaste.load_data()
        self.assertEqual(ewaste.waste_items, [])

    def test_load_corrupt_json_resets_list(self):
        with open("ewaste_data.json", "w", encoding="utf-8") as handle:
            handle.write("{not json")
        ewaste.waste_items = [sample_item()]
        ewaste.load_data()
        self.assertEqual(ewaste.waste_items, [])

    def test_load_non_list_resets_list(self):
        with open("ewaste_data.json", "w", encoding="utf-8") as handle:
            json.dump({"id": "WST1"}, handle)
        ewaste.waste_items = [sample_item()]
        ewaste.load_data()
        self.assertEqual(ewaste.waste_items, [])

    def test_save_and_load_round_trip(self):
        items = [sample_item(), sample_item("WST1001", "Phone", weight=1.2)]
        ewaste.waste_items = items
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ewaste.save_data()
        self.assertIn("Data saved successfully!", out.getvalue())
        ewaste.waste_items = []
        ewaste.load_data()
        self.assertEqual(ewaste.waste_items, items)


class AddItemTests(EwasteBase):
    def test_add_valid_item(self):
        out = self.call(ewaste.add_item, "Phone", "2", "2.5", "100", items=[])
        self.assertIn("Item added successfully!", out)
        self.assertEqual(len(ewaste.waste_items), 1)
        item = ewaste.waste_items[0]
        self.assertRegex(item["id"], r"^WST\d{4}$")
        self.assertEqual(item["device_name"], "Phone")
        self.assertEqual(item["category"], "Hazardous")
        self.assertEqual(item["weight"], 2.5)
        self.assertEqual(item["fee_per_kg"], 100.0)
        self.assertEqual(item["status"], "Stored")

    def test_add_rejects_empty_device_name(self):
        out = self.call(ewaste.add_item, "   ", "1", "1", "10", items=[])
        self.assertIn("Device name cannot be empty!", out)
        self.assertEqual(ewaste.waste_items, [])

    def test_add_rejects_non_positive_weight(self):
        out = self.call(ewaste.add_item, "Phone", "1", "0", "10", items=[])
        self.assertIn("Weight must be positive!", out)
        self.assertEqual(ewaste.waste_items, [])

    def test_add_rejects_negative_fee(self):
        out = self.call(ewaste.add_item, "Phone", "1", "1", "-5", items=[])
        self.assertIn("Fee cannot be negative!", out)
        self.assertEqual(ewaste.waste_items, [])

    def test_add_rejects_non_numeric_weight(self):
        out = self.call(ewaste.add_item, "Phone", "1", "abc", items=[])
        self.assertIn("Value Error", out)
        self.assertEqual(ewaste.waste_items, [])

    def test_add_rejects_when_storage_limit_would_be_exceeded(self):
        existing = sample_item(weight=999.5)
        out = self.call(ewaste.add_item, "Phone", "1", "1", "10", items=[existing])
        self.assertIn("Storage is full!", out)
        self.assertEqual(len(ewaste.waste_items), 1)

    def test_generate_item_id_skips_existing_ids(self):
        ewaste.waste_items = [sample_item("WST4321")]
        with patch("main.random.randint", side_effect=[4321, 1234]):
            new_id = ewaste.generate_item_id()
        self.assertEqual(new_id, "WST1234")


class UpdateDeleteTests(EwasteBase):
    def test_update_weight_within_limit(self):
        item = sample_item(weight=3.0)
        out = self.call(ewaste.update_item, "WST1000", "4.0", items=[item])
        self.assertIn("Item updated successfully!", out)
        self.assertEqual(ewaste.waste_items[0]["weight"], 4.0)

    def test_update_rejects_increase_over_storage_limit(self):
        item = sample_item(weight=3.0)
        other = sample_item("WST2000", weight=996.0)
        out = self.call(ewaste.update_item, "WST1000", "5.0", items=[item, other])
        self.assertIn("Storage is full!", out)
        self.assertEqual(ewaste.waste_items[0]["weight"], 3.0)

    def test_update_missing_item(self):
        out = self.call(ewaste.update_item, "WST9999", "1", items=[sample_item()])
        self.assertIn("Item not found!", out)

    def test_delete_item(self):
        items = [sample_item(), sample_item("WST2000")]
        out = self.call(ewaste.delete_item, "WST1000", items=items)
        self.assertIn("Item deleted successfully!", out)
        self.assertEqual([i["id"] for i in ewaste.waste_items], ["WST2000"])

    def test_delete_missing_item(self):
        out = self.call(ewaste.delete_item, "WST9999", items=[sample_item()])
        self.assertIn("Item not found!", out)
        self.assertEqual(len(ewaste.waste_items), 1)

    def test_mark_recycled(self):
        item = sample_item()
        out = self.call(ewaste.mark_recycled, "WST1000", items=[item])
        self.assertIn("Item marked as recycled!", out)
        self.assertEqual(ewaste.waste_items[0]["status"], "Recycled")


class DisplaySearchSortTests(EwasteBase):
    def test_display_items(self):
        out = self.call(ewaste.display_items, items=[sample_item()])
        self.assertIn("Old Laptop", out)
        self.assertIn("WST1000", out)

    def test_display_items_empty(self):
        out = self.call(ewaste.display_items, items=[])
        self.assertIn("No records available!", out)

    def test_search_by_id_and_name(self):
        items = [sample_item(), sample_item("WST2000", "Cracked Phone", weight=1.0)]
        out = self.call(ewaste.search_item, "1", "WST2000", items=items)
        self.assertIn("Cracked Phone", out)
        out = self.call(ewaste.search_item, "2", "  cracked phone ", items=items)
        self.assertIn("Cracked Phone", out)

    def test_search_missing(self):
        out = self.call(ewaste.search_item, "1", "WST9999", items=[sample_item()])
        self.assertIn("Item not found!", out)

    def test_sort_by_weight_descending(self):
        items = [sample_item("WST1", "Light", weight=1.0),
                 sample_item("WST2", "Heavy", weight=9.0)]
        out = self.call(ewaste.sort_items, "1", items=items)
        self.assertLess(out.index("Heavy"), out.index("Light"))

    def test_sort_by_category(self):
        items = [sample_item("WST1", "Zed", category="Recyclable"),
                 sample_item("WST2", "Alpha", category="Hazardous")]
        out = self.call(ewaste.sort_items, "2", items=items)
        self.assertLess(out.index("Alpha"), out.index("Zed"))

    def test_sort_invalid_option(self):
        out = self.call(ewaste.sort_items, "9", items=[sample_item()])
        self.assertIn("Invalid sorting option!", out)


class FeeStorageHazardReportTests(EwasteBase):
    def test_calculate_fee_applies_discount_over_50kg(self):
        items = [sample_item("WST1", weight=30.0, fee=10.0),
                 sample_item("WST2", weight=25.0, fee=10.0)]
        out = self.call(ewaste.calculate_fee, "WST1", "y", "WST2", "n", items=items)
        self.assertIn("Total Weight : 55.0 kg", out)
        self.assertIn("Total Fee    : 550.0", out)
        self.assertIn("Discount     : 27.5", out)
        self.assertIn("Final Amount : 522.5", out)

    def test_calculate_fee_no_discount_at_50kg(self):
        items = [sample_item("WST1", weight=50.0, fee=2.0)]
        out = self.call(ewaste.calculate_fee, "WST1", "n", items=items)
        self.assertIn("Discount     : 0", out)
        self.assertIn("Final Amount : 100.0", out)

    def test_calculate_fee_with_no_items(self):
        out = self.call(ewaste.calculate_fee, "WST9999", "n", items=[])
        self.assertIn("No items selected!", out)

    def test_calculate_fee_reprompts_for_invalid_continue_answer(self):
        items = [sample_item("WST1", weight=1.0, fee=10.0)]
        out = self.call(ewaste.calculate_fee, "WST1", "maybe", "n", items=items)
        self.assertIn("Please enter Y or N.", out)
        self.assertIn("Final Amount : 10.0", out)

    def test_storage_status_warnings(self):
        out = self.call(ewaste.storage_status, items=[sample_item(weight=850.0)])
        self.assertIn("WARNING: Storage exceeds 80%!", out)
        self.assertNotIn("STORAGE FULL!", out)
        out = self.call(ewaste.storage_status, items=[sample_item(weight=1000.0)])
        self.assertIn("STORAGE FULL!", out)

    def test_hazard_alert_only_old_hazardous_items(self):
        old_date = (datetime.now().date() - timedelta(days=40)).strftime("%Y-%m-%d")
        fresh_date = (datetime.now().date() - timedelta(days=5)).strftime("%Y-%m-%d")
        items = [
            sample_item("WST1", "Old Battery", "Hazardous", date_added=old_date),
            sample_item("WST2", "New Battery", "Hazardous", date_added=fresh_date),
            sample_item("WST3", "Old Chair", "Recyclable", date_added=old_date),
        ]
        out = self.call(ewaste.hazard_alert, items=items)
        self.assertIn("Old Battery", out)
        self.assertNotIn("New Battery", out)
        self.assertNotIn("Old Chair", out)

    def test_hazard_alert_none(self):
        items = [sample_item("WST1", "New Battery", "Hazardous",
                             date_added=datetime.now().strftime("%Y-%m-%d"))]
        out = self.call(ewaste.hazard_alert, items=items)
        self.assertIn("No hazardous alerts found!", out)

    def test_generate_report_writes_file(self):
        items = [sample_item("WST1", weight=2.0, fee=150.0),
                 sample_item("WST2", weight=3.0, fee=100.0)]
        out = self.call(ewaste.generate_report, items=items)
        self.assertIn("Report generated successfully!", out)
        with open("ewaste_report.txt", encoding="utf-8") as handle:
            report = handle.read()
        self.assertIn("Total Items Processed : 2", report)
        self.assertIn("Total Weight Collected: 5.0 kg", report)
        self.assertIn("Total Recycling Fees  : 600.0", report)


class MainLoopTests(EwasteBase):
    def test_invalid_choice_then_exit_saves_data(self):
        items = [sample_item()]
        with open("ewaste_data.json", "w", encoding="utf-8") as handle:
            json.dump(items, handle)
        out = self.call(ewaste.main, "99", "12")
        self.assertIn("Invalid menu choice!", out)
        self.assertIn("Exiting program...", out)
        with open("ewaste_data.json", encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(len(saved), 1)


if __name__ == "__main__":
    unittest.main()