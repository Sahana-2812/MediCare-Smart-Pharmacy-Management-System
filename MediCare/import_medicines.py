
import pandas as pd
from db import get_db_connection
from pathlib import Path

# Excel file location
BASE_DIR = Path(__file__).resolve().parent
EXCEL_FILE = BASE_DIR / "data" / "MediCare_Common_Medicines.xlsx"

SHEET_NAME = "10K Active Medicines"

# Read Excel data
df = pd.read_excel(EXCEL_FILE, sheet_name=SHEET_NAME)
df = df.fillna("")

connection = get_db_connection()

try:
    with connection.cursor() as cursor:

        # Create medicines table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS medicines (
                id BIGINT PRIMARY KEY,
                name VARCHAR(500),
                price DECIMAL(10,2),
                is_discontinued VARCHAR(20),
                manufacturer_name VARCHAR(255),
                medicine_type VARCHAR(100),
                pack_size_label VARCHAR(255),
                composition1 TEXT,
                composition2 TEXT
            )
        """)

        # Clear previous imported catalogue records
        cursor.execute("TRUNCATE TABLE medicines")

        # Insert medicines
        insert_query = """
            INSERT INTO medicines (
                id, name, price, is_discontinued,
                manufacturer_name, medicine_type,
                pack_size_label, composition1, composition2
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        records = []

        for _, row in df.iterrows():

            price_value = row["price(₹)"]

            if price_value == "":
                price_value = None

            records.append((
                int(row["id"]),
                str(row["name"]),
                price_value,
                str(row["Is_discontinued"]),
                str(row["manufacturer_name"]),
                str(row["type"]),
                str(row["pack_size_label"]),
                str(row["short_composition1"]),
                str(row["short_composition2"])
            ))

        cursor.executemany(insert_query, records)

    connection.commit()

    print("Medicine catalogue imported successfully!")
    print("Total records imported:", len(records))

except Exception as error:
    connection.rollback()
    print("Import failed:", error)

finally:
    connection.close()
