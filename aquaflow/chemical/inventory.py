from datetime import datetime, timedelta
from collections import defaultdict

from aquaflow.core.models import ChemicalStock
from aquaflow.core.enums import ChemicalType
from aquaflow.core.exceptions import ChemicalInventoryError


class ChemicalInventory:
    def __init__(self):
        self._stocks = {}  # ChemicalType -> ChemicalStock
        self._consumption_log = defaultdict(list)  # ChemicalType -> [(ts, amount_kg)]

    def add_stock(self, chemical: ChemicalType, quantity_kg, unit_cost=0,
                  supplier="", reorder_point=100):
        if chemical in self._stocks:
            self._stocks[chemical].quantity_kg += quantity_kg
            self._stocks[chemical].last_delivery = datetime.now()
            if unit_cost > 0:
                self._stocks[chemical].unit_cost = unit_cost
        else:
            self._stocks[chemical] = ChemicalStock(
                chemical=chemical,
                quantity_kg=quantity_kg,
                unit_cost=unit_cost,
                supplier=supplier,
                reorder_point_kg=reorder_point,
                last_delivery=datetime.now(),
            )

    def consume(self, chemical: ChemicalType, amount_kg):
        if chemical not in self._stocks:
            raise ChemicalInventoryError(f"No stock for {chemical.value}")

        stock = self._stocks[chemical]
        if amount_kg > stock.quantity_kg:
            raise ChemicalInventoryError(
                f"Insufficient {chemical.value}: need {amount_kg:.1f} kg, "
                f"have {stock.quantity_kg:.1f} kg"
            )

        stock.consume(amount_kg)
        self._consumption_log[chemical].append((datetime.now(), amount_kg))

    def check_levels(self):
        alerts = []
        for chem, stock in self._stocks.items():
            status = "ok"
            if stock.needs_reorder:
                status = "reorder"
            if stock.quantity_kg <= stock.reorder_point_kg * 0.3:
                status = "critical"

            alerts.append({
                "chemical": chem.value,
                "quantity_kg": round(stock.quantity_kg, 1),
                "reorder_point": stock.reorder_point_kg,
                "status": status,
                "value": round(stock.stock_value, 2),
            })
        return alerts

    def get_stock(self, chemical):
        return self._stocks.get(chemical)

    def get_usage_report(self, chemical, days=30):
        log = self._consumption_log.get(chemical, [])
        cutoff = datetime.now() - timedelta(days=days)
        recent = [(ts, amt) for ts, amt in log if ts >= cutoff]

        total = sum(a for _, a in recent)
        daily_avg = total / days if days > 0 else 0

        stock = self._stocks.get(chemical)
        days_remaining = stock.quantity_kg / daily_avg if daily_avg > 0 else float('inf')

        return {
            "chemical": chemical.value,
            "period_days": days,
            "total_consumed_kg": round(total, 2),
            "daily_average_kg": round(daily_avg, 2),
            "current_stock_kg": round(stock.quantity_kg, 1) if stock else 0,
            "days_remaining": round(days_remaining, 0),
            "num_transactions": len(recent),
        }

    def estimate_reorder_date(self, chemical):
        report = self.get_usage_report(chemical)
        if report["daily_average_kg"] <= 0:
            return None
        stock = self._stocks.get(chemical)
        if not stock:
            return None

        days_until_reorder = (stock.quantity_kg - stock.reorder_point_kg) / report["daily_average_kg"]
        if days_until_reorder < 0:
            return datetime.now()  # already past reorder point
        return datetime.now() + timedelta(days=days_until_reorder)

    # TODO: add delivery scheduling with lead time

    @property
    def chemicals(self):
        return list(self._stocks.keys())

    def __repr__(self):
        n = len(self._stocks)
        return f"ChemicalInventory({n} chemicals)"
