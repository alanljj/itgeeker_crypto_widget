import csv
import os
from pathlib import Path
from core.config import get_user_config_dir


class HoldingsManager:
    def __init__(self, filepath=None):
        if filepath is None:
            filepath = get_user_config_dir() / "holdings_crypto.csv"
        else:
            filepath = Path(filepath)
        self.filepath = str(filepath)

        # Migrate from project directory if needed
        project_csv = Path(__file__).resolve().parent.parent / "holdings.csv"
        target_csv = Path(self.filepath)
        if project_csv.exists() and not target_csv.exists():
            try:
                import shutil
                target_csv.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(project_csv), str(target_csv))
                print(f"Migrated holdings from {project_csv} to {target_csv}")
            except Exception as e:
                print(f"Failed to migrate holdings: {e}")
        
    def load(self):
        data = {}
        if not os.path.exists(self.filepath):
            return data
            
        try:
            with open(self.filepath, mode='r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    symbol = row.get("symbol", "").strip()
                    if symbol:
                        data[symbol] = {
                            "amount": float(row.get("amount", 0.0)),
                            "cost": float(row.get("cost", 0.0))
                        }
        except Exception as e:
            print(f"Error reading holdings CSV: {e}")
        return data

    def save(self, data):
        try:
            with open(self.filepath, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=["symbol", "amount", "cost"])
                writer.writeheader()
                for symbol, vals in data.items():
                    writer.writerow({
                        "symbol": symbol,
                        "amount": vals.get("amount", 0.0),
                        "cost": vals.get("cost", 0.0)
                    })
            return True
        except Exception as e:
            print(f"Error writing holdings CSV: {e}")
            return False
