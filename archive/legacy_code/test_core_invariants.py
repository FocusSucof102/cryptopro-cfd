"""Blyskawiczne testy jednostkowe offline (0.2s) sprawdzajace zelazne reguly matematyczne i izolacje wtyczek."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import trade_card_mod as tcm
import planner_mod as pm
import risk_guard_mod as rgm
import hook_bus_mod as hbus
import paper_ai_distiller_mod as paid

class TestCoreInvariants(unittest.TestCase):
    """Weryfikuje niezmienniki matematyczne i bezpieczenstwo rdzenia bez uzycia sieci."""

    def test_bitbase_3usd_risk_plan(self):
        """Sprawdza dokladnosc wyliczania sztuk, SL oraz celow TP1-TP3 pod stale ryzyko 3.00$."""
        plan = tcm.calc_bitbase_3usd_plan("BTCUSDT", "LONG", 100.0, 98.0, risk_usd=3.0, lev=10)
        self.assertEqual(plan["qty"], 1.5)
        self.assertEqual(plan["tp1"], 101.5)
        self.assertEqual(plan["tp2"], 103.0)
        self.assertEqual(plan["tp3"], 105.0)
        self.assertEqual(plan["marg"], 15.0)

    def test_planner_stop_normalization(self):
        """Sprawdza czy normalize_stop wymusza zakres 1.2-1.6 ATR i blokuje SL > 2% ceny."""
        sl_ok = pm.normalize_stop(100.0, 99.5, 1.0, "LONG")
        self.assertEqual(sl_ok, 98.8)
        sl_too_wide = pm.normalize_stop(100.0, 95.0, 2.0, "LONG")
        self.assertIsNone(sl_too_wide)

    def test_safe_lock_threshold(self):
        """Sprawdza czy Safe-Lock poprawnie ocenia sygnaly ponizej progu PLATINUM."""
        ok_hi, _ = rgm.check_safe_lock_filter(75)
        self.assertTrue(ok_hi)

    def test_hook_bus_fault_isolation(self):
        """Sprawdza czy blad wewnatrz jednej wtyczki nie przerywa pracy Hook Bus."""
        class BrokenPlugin:
            def on_test_ping(self):
                raise RuntimeError("Symulowana awaria wtyczki")
        class HealthyPlugin:
            def on_test_ping(self):
                return "ALIVE"
        hbus._LOADED = [BrokenPlugin(), HealthyPlugin()]
        res = hbus.emit("on_test_ping")
        self.assertEqual(res, ["ALIVE"])
        hbus.reload_plugins()

    def test_combat_readiness_shape(self):
        """Sprawdza strukture zwrotna licznika sprawnosci bojowej AI oraz ludzkiej."""
        ai_r = paid.calc_real_combat_readiness()
        hu_r = paid.calc_human_readiness_and_history()
        self.assertIn("pct", ai_r)
        self.assertIn("human_pct", hu_r)
        self.assertTrue(0 <= ai_r["pct"] <= 100)
        self.assertTrue(0 <= hu_r["human_pct"] <= 100)

if __name__ == "__main__":
    unittest.main(verbosity=2)

