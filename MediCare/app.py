
from flask import Flask, render_template, request, redirect, url_for, flash
from db import get_db_connection
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
import uuid
import json
import math


app = Flask(__name__)
app.secret_key = "medicare_pharmacy_secret_key"

DEFAULT_MARKUP = Decimal("0.25")


# ==================================================
# 1. DASHBOARD
# ==================================================

@app.route("/")
def dashboard():

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM medicines
            """)
            total_medicines = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COALESCE(SUM(quantity), 0) AS total
                FROM inventory
                WHERE expiry_date >= CURDATE()
            """)
            available_stock = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM (
                    SELECT medicine_id
                    FROM inventory
                    WHERE expiry_date >= CURDATE()
                    GROUP BY medicine_id
                    HAVING SUM(quantity) <= MAX(reorder_level)
                ) AS low_stock
            """)
            low_stock_alerts = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COALESCE(SUM(total_amount), 0) AS revenue
                FROM sales
                WHERE DATE(sale_date) = CURDATE()
            """)
            today_revenue = cursor.fetchone()["revenue"]

        return render_template(
            "dashboard.html",
            total_medicines=total_medicines,
            available_stock=available_stock,
            low_stock_alerts=low_stock_alerts,
            today_revenue=today_revenue
        )

    finally:
        connection.close()


# ==================================================
# 2. MEDICINE CATALOGUE
# ==================================================

@app.route("/medicines")
def medicines():

    search_query = request.args.get("search", "").strip()

    page = request.args.get("page", 1, type=int)
    page = max(page, 1)

    per_page = 50
    offset = (page - 1) * per_page

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            if search_query:

                search_value = f"%{search_query}%"

                cursor.execute("""
                    SELECT COUNT(*) AS total
                    FROM medicines
                    WHERE CAST(id AS CHAR) LIKE %s
                       OR name LIKE %s
                       OR manufacturer_name LIKE %s
                       OR composition1 LIKE %s
                       OR composition2 LIKE %s
                """, (
                    search_value,
                    search_value,
                    search_value,
                    search_value,
                    search_value
                ))

                result_count = cursor.fetchone()["total"]

                cursor.execute("""
                    SELECT *
                    FROM medicines
                    WHERE CAST(id AS CHAR) LIKE %s
                       OR name LIKE %s
                       OR manufacturer_name LIKE %s
                       OR composition1 LIKE %s
                       OR composition2 LIKE %s
                    ORDER BY name
                    LIMIT %s OFFSET %s
                """, (
                    search_value,
                    search_value,
                    search_value,
                    search_value,
                    search_value,
                    per_page,
                    offset
                ))

            else:

                cursor.execute("""
                    SELECT COUNT(*) AS total
                    FROM medicines
                """)

                result_count = cursor.fetchone()["total"]

                cursor.execute("""
                    SELECT *
                    FROM medicines
                    ORDER BY name
                    LIMIT %s OFFSET %s
                """, (per_page, offset))

            medicine_list = cursor.fetchall()

        total_pages = max(1, math.ceil(result_count / per_page))

        return render_template(
            "medicines.html",
            medicines=medicine_list,
            search_query=search_query,
            result_count=result_count,
            page=page,
            total_pages=total_pages
        )

    finally:
        connection.close()


# ==================================================
# 3. INVENTORY MANAGEMENT
# ==================================================

@app.route("/inventory", methods=["GET", "POST"])
def inventory():

    connection = get_db_connection()

    try:

        # ------------------------------------------
        # POST: ADD NEW STOCK
        # ------------------------------------------

        if request.method == "POST":

            medicine_id = request.form.get("medicine_id")
            quantity = request.form.get("quantity")
            purchase_price = request.form.get("purchase_price")
            expiry_date = request.form.get("expiry_date")
            supplier_name = request.form.get(
                "supplier_name", ""
            ).strip()
            reorder_level = request.form.get(
                "reorder_level", 10
            )

            try:

                medicine_id = int(medicine_id)
                quantity = int(quantity)
                purchase_price = Decimal(purchase_price)
                reorder_level = int(reorder_level)

                if (
                    medicine_id <= 0
                    or quantity <= 0
                    or purchase_price <= 0
                    or reorder_level < 0
                    or not expiry_date
                ):
                    raise ValueError("Invalid stock details.")

                # Validate expiry date.
                expiry_value = date.fromisoformat(expiry_date)

                if expiry_value < date.today():
                    raise ValueError(
                        "Expiry date cannot be in the past."
                    )

                # Automatically calculate 25% markup.
                selling_price = (
                    purchase_price * (Decimal("1") + DEFAULT_MARKUP)
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )

                # Calculate profit per unit.
                profit = selling_price - purchase_price

                # ALWAYS generate a fresh batch reference.
                # Never trust a batch number submitted by the browser.
                batch_number = (
                    "MC-" + uuid.uuid4().hex[:12].upper()
                )

            except (
                ValueError,
                TypeError,
                InvalidOperation
            ) as error:

                flash(
                    f"Please enter valid stock details: {error}",
                    "error"
                )

                return redirect(url_for("inventory"))

            with connection.cursor() as cursor:

                # Confirm medicine exists.
                cursor.execute("""
                    SELECT id, name
                    FROM medicines
                    WHERE id = %s
                """, (medicine_id,))

                medicine = cursor.fetchone()

                if not medicine:
                    raise ValueError(
                        "Selected medicine was not found."
                    )

                # Save stock with the generated batch reference.
                cursor.execute("""
                    INSERT INTO inventory (
                        medicine_id,
                        batch_number,
                        quantity,
                        purchase_price,
                        selling_price,
                        expiry_date,
                        supplier_name,
                        reorder_level
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    medicine_id,
                    batch_number,
                    quantity,
                    purchase_price,
                    selling_price,
                    expiry_date,
                    supplier_name,
                    reorder_level
                ))

            connection.commit()

            flash(
                f"Stock added successfully! "
                f"Medicine: {medicine['name']} | "
                f"Batch: {batch_number} | "
                f"Selling price: Rs. {selling_price} | "
                f"Profit per unit: Rs. {profit}",
                "success"
            )

            return redirect(url_for("inventory"))

        # ------------------------------------------
        # GET: LOAD INVENTORY FORM
        # ------------------------------------------

        with connection.cursor() as cursor:

            # Load medicines and last purchase price.
            cursor.execute("""
                SELECT
                    m.id,
                    m.name,

                    (
                        SELECT i.purchase_price
                        FROM inventory i
                        WHERE i.medicine_id = m.id
                        ORDER BY
                            i.created_at DESC,
                            i.inventory_id DESC
                        LIMIT 1
                    ) AS last_purchase_price

                FROM medicines m
                ORDER BY m.name
            """)

            medicine_list = cursor.fetchall()

            # Load current inventory.
            cursor.execute("""
                SELECT
                    i.*,
                    m.name AS medicine_name
                FROM inventory i
                JOIN medicines m
                    ON i.medicine_id = m.id
                ORDER BY i.created_at DESC
            """)

            inventory_list = cursor.fetchall()

            # Load previously used suppliers.
            cursor.execute("""
                SELECT DISTINCT supplier_name
                FROM inventory
                WHERE supplier_name IS NOT NULL
                  AND supplier_name != ''
                ORDER BY supplier_name
            """)

            suppliers = cursor.fetchall()

        # Generate a new preview whenever the form is loaded.
        generated_batch = (
            "MC-" + uuid.uuid4().hex[:12].upper()
        )

        return render_template(
            "inventory.html",
            medicines=medicine_list,
            inventory=inventory_list,
            suppliers=suppliers,
            generated_batch=generated_batch,
            today=date.today().isoformat()
        )

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


# ==================================================
# 4. MEDICINE AVAILABILITY
# ==================================================

@app.route("/availability")
def availability():

    search_query = request.args.get("search", "").strip()

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            query = """
                SELECT
                    m.id AS medicine_id,
                    m.name,
                    m.manufacturer_name,

                    COALESCE(
                        SUM(
                            CASE
                                WHEN i.expiry_date >= CURDATE()
                                THEN i.quantity
                                ELSE 0
                            END
                        ), 0
                    ) AS available_quantity

                FROM medicines m

                LEFT JOIN inventory i
                    ON m.id = i.medicine_id
            """

            if search_query:

                query += """
                    WHERE m.name LIKE %s
                       OR CAST(m.id AS CHAR) LIKE %s
                       OR m.manufacturer_name LIKE %s

                    GROUP BY
                        m.id,
                        m.name,
                        m.manufacturer_name

                    ORDER BY
                        m.name

                    LIMIT 200
                """

                search_value = f"%{search_query}%"

                cursor.execute(query, (
                    search_value,
                    search_value,
                    search_value
                ))

            else:

                query += """
                    GROUP BY
                        m.id,
                        m.name,
                        m.manufacturer_name

                    ORDER BY
                        m.name

                    LIMIT 100
                """

                cursor.execute(query)

            availability_list = cursor.fetchall()

        return render_template(
            "availability.html",
            medicines=availability_list,
            search_query=search_query
        )

    finally:
        connection.close()


# ==================================================
# 5. EXPIRY MANAGEMENT
# ==================================================

@app.route("/expiry")
def expiry():

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    i.inventory_id,
                    i.medicine_id,
                    m.name AS medicine_name,
                    i.batch_number,
                    i.quantity,
                    i.expiry_date,
                    i.supplier_name,

                    CASE
                        WHEN i.expiry_date < CURDATE()
                            THEN 'Expired'

                        WHEN i.expiry_date <= DATE_ADD(
                            CURDATE(), INTERVAL 30 DAY
                        )
                            THEN 'Expiring Soon'

                        ELSE 'Safe'
                    END AS expiry_status

                FROM inventory i

                JOIN medicines m
                    ON i.medicine_id = m.id

                ORDER BY i.expiry_date ASC
            """)

            expiry_list = cursor.fetchall()

            cursor.execute("""
                SELECT

                    SUM(
                        CASE
                            WHEN expiry_date < CURDATE()
                            THEN 1 ELSE 0
                        END
                    ) AS expired_count,

                    SUM(
                        CASE
                            WHEN expiry_date >= CURDATE()
                             AND expiry_date <= DATE_ADD(
                                CURDATE(), INTERVAL 30 DAY
                             )
                            THEN 1 ELSE 0
                        END
                    ) AS expiring_count,

                    SUM(
                        CASE
                            WHEN expiry_date > DATE_ADD(
                                CURDATE(), INTERVAL 30 DAY
                            )
                            THEN 1 ELSE 0
                        END
                    ) AS safe_count

                FROM inventory
            """)

            expiry_summary = cursor.fetchone()

        return render_template(
            "expiry.html",
            inventory=expiry_list,
            expiry_summary=expiry_summary
        )

    finally:
        connection.close()


# ==================================================
# 6. BILLING
# ==================================================


@app.route("/billing", methods=["GET", "POST"])
def billing():
    connection = get_db_connection()

    try:
        if request.method == "GET":
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        i.medicine_id,
                        m.name,
                        i.selling_price,
                        i.quantity AS available_quantity
                    FROM inventory i
                    JOIN medicines m ON i.medicine_id = m.id
                    WHERE i.quantity > 0
                      AND i.expiry_date >= CURDATE()
                      AND i.expiry_date = (
                          SELECT MIN(i2.expiry_date)
                          FROM inventory i2
                          WHERE i2.medicine_id = i.medicine_id
                            AND i2.quantity > 0
                            AND i2.expiry_date >= CURDATE()
                      )
                    ORDER BY m.name
                """)
                medicines = cursor.fetchall()

            return render_template(
                "billing.html",
                medicines=medicines
            )

        # Read the complete JSON object sent by billing.html.
        bill_data = json.loads(request.form.get("bill_data", "{}"))

        if not isinstance(bill_data, dict):
            raise ValueError("Invalid bill data.")

        customer_name = str(
            bill_data.get("customer_name", "")
        ).strip()

        customer_phone = str(
            bill_data.get("customer_phone", "")
        ).strip()

        payment_method = str(
            bill_data.get("payment_method", "")
        ).strip()

        items = bill_data.get("items", [])

        if payment_method not in ["Cash", "UPI", "Card"]:
            raise ValueError("Please select a valid payment method.")

        if not isinstance(items, list) or not items:
            raise ValueError("Please add at least one medicine.")

        discount = Decimal(
            str(bill_data.get("discount", 0))
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        if discount < 0:
            raise ValueError("Discount cannot be negative.")

        subtotal = Decimal("0.00")
        bill_items = []

        with connection.cursor() as cursor:

            # Validate stock and calculate actual prices from MySQL.
            for item in items:
                medicine_id = int(item["medicine_id"])
                quantity = int(item["quantity"])

                if quantity <= 0:
                    raise ValueError("Quantity must be greater than zero.")

                cursor.execute("""
                    SELECT
                        i.inventory_id,
                        i.medicine_id,
                        i.quantity,
                        i.selling_price,
                        m.name
                    FROM inventory i
                    JOIN medicines m ON i.medicine_id = m.id
                    WHERE i.medicine_id = %s
                      AND i.quantity > 0
                      AND i.expiry_date >= CURDATE()
                    ORDER BY i.expiry_date ASC
                    LIMIT 1
                    FOR UPDATE
                """, (medicine_id,))

                stock = cursor.fetchone()

                if not stock:
                    raise ValueError(
                        f"No valid stock for medicine ID {medicine_id}."
                    )

                if quantity > stock["quantity"]:
                    raise ValueError(
                        f"Insufficient stock for {stock['name']}. "
                        f"Available: {stock['quantity']}."
                    )

                unit_price = Decimal(str(stock["selling_price"]))

                item_subtotal = (
                    unit_price * quantity
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )

                subtotal += item_subtotal

                bill_items.append({
                    "inventory_id": stock["inventory_id"],
                    "medicine_id": medicine_id,
                    "name": stock["name"],
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "subtotal": item_subtotal
                })

            if discount > subtotal:
                raise ValueError(
                    "Discount cannot exceed subtotal."
                )

            # Discount is applied before GST.
            taxable_total = subtotal - discount

            # Allocate discount proportionately to each medicine.
            allocated_discount = Decimal("0.00")
            cgst_total = Decimal("0.00")
            sgst_total = Decimal("0.00")

            for index, item in enumerate(bill_items):

                if index == len(bill_items) - 1:
                    item_discount = (
                        discount - allocated_discount
                    )
                elif subtotal > 0:
                    item_discount = (
                        discount * item["subtotal"] / subtotal
                    ).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP
                    )
                    allocated_discount += item_discount
                else:
                    item_discount = Decimal("0.00")

                item_taxable = (
                    item["subtotal"] - item_discount
                )

                item_cgst = (
                    item_taxable * Decimal("0.025")
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )

                item_sgst = (
                    item_taxable * Decimal("0.025")
                ).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )

                item["taxable_amount"] = item_taxable
                item["cgst"] = item_cgst
                item["sgst"] = item_sgst

                cgst_total += item_cgst
                sgst_total += item_sgst

            total_amount = (
                taxable_total + cgst_total + sgst_total
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            invoice_number = (
                "MED-" + uuid.uuid4().hex[:10].upper()
            )

            cursor.execute("""
                INSERT INTO sales (
                    invoice_number,
                    customer_name,
                    customer_phone,
                    subtotal,
                    discount,
                    cgst,
                    sgst,
                    total_amount,
                    payment_method
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                invoice_number,
                customer_name,
                customer_phone,
                subtotal,
                discount,
                cgst_total,
                sgst_total,
                total_amount,
                payment_method
            ))

            sale_id = cursor.lastrowid

            # Save item details and update stock.
            for item in bill_items:

                cursor.execute("""
                    INSERT INTO sale_items (
                        sale_id,
                        medicine_id,
                        inventory_id,
                        quantity,
                        unit_price,
                        subtotal,
                        taxable_amount,
                        cgst,
                        sgst
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    sale_id,
                    item["medicine_id"],
                    item["inventory_id"],
                    item["quantity"],
                    item["unit_price"],
                    item["subtotal"],
                    item["taxable_amount"],
                    item["cgst"],
                    item["sgst"]
                ))

                cursor.execute("""
                    UPDATE inventory
                    SET quantity = quantity - %s
                    WHERE inventory_id = %s
                """, (
                    item["quantity"],
                    item["inventory_id"]
                ))

        connection.commit()

        flash("Bill generated successfully!", "success")

        return redirect(url_for("invoice", sale_id=sale_id))

    except (
        ValueError,
        KeyError,
        TypeError,
        InvalidOperation,
        json.JSONDecodeError
    ) as error:

        connection.rollback()
        flash(f"Unable to generate bill: {error}", "error")
        return redirect(url_for("billing"))

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



# ==================================================
# 7. INVOICE
# ==================================================

@app.route("/invoice/<int:sale_id>")
def invoice(sale_id):

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM sales
                WHERE sale_id = %s
            """, (sale_id,))

            sale = cursor.fetchone()

            if not sale:
                flash("Invoice not found.", "error")
                return redirect(url_for("sales_history"))

            cursor.execute("""
                SELECT
                    si.*,
                    m.name

                FROM sale_items si

                JOIN medicines m
                    ON si.medicine_id = m.id

                WHERE si.sale_id = %s
            """, (sale_id,))

            sale_items = cursor.fetchall()

        return render_template(
            "invoice.html",
            sale=sale,
            sale_items=sale_items
        )

    finally:
        connection.close()


# ==================================================
# 8. SALES HISTORY
# ==================================================

@app.route("/sales-history")
def sales_history():

    search = request.args.get(
        "search", ""
    ).strip()

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            # Overall sales summary.
            cursor.execute("""
                SELECT
                    COUNT(*) AS total_invoices,
                    COALESCE(SUM(total_amount), 0) AS total_revenue

                FROM sales
            """)

            summary = cursor.fetchone()

            # Search transactions.
            if search:

                search_value = f"%{search}%"

                cursor.execute("""
                    SELECT *
                    FROM sales

                    WHERE invoice_number LIKE %s
                       OR customer_name LIKE %s
                       OR customer_phone LIKE %s

                    ORDER BY sale_date DESC
                """, (
                    search_value,
                    search_value,
                    search_value
                ))

            else:

                cursor.execute("""
                    SELECT *
                    FROM sales
                    ORDER BY sale_date DESC
                """)

            sales = cursor.fetchall()

        return render_template(
            "sales_history.html",
            sales=sales,
            search=search,
            summary=summary
        )

    finally:
        connection.close()


# ==================================================
# 9. SETTINGS
# ==================================================

@app.route("/settings", methods=["GET", "POST"])
def settings():

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS pharmacy_settings (
                    setting_key VARCHAR(100) PRIMARY KEY,
                    setting_value TEXT
                )
            """)

            connection.commit()

            if request.method == "POST":

                values = {
                    "pharmacy_name": request.form.get("pharmacy_name", "").strip(),
                    "phone": request.form.get("phone", "").strip(),
                    "email": request.form.get("email", "").strip(),
                    "address": request.form.get("address", "").strip(),
                    "default_reorder_level": request.form.get(
                        "default_reorder_level", "10"
                    ).strip(),
                    "tax_rate": request.form.get("tax_rate", "0").strip()
                }

                try:
                    reorder_level = int(values["default_reorder_level"])
                    tax_rate = Decimal(values["tax_rate"])

                    if not values["pharmacy_name"]:
                        raise ValueError("Pharmacy name is required.")

                    if reorder_level < 0:
                        raise ValueError("Reorder level cannot be negative.")

                    if tax_rate < 0 or tax_rate > 100:
                        raise ValueError("Tax rate must be between 0 and 100.")

                except (ValueError, InvalidOperation) as error:
                    raise ValueError(f"Please check settings: {error}")

                for key, value in values.items():

                    cursor.execute("""
                        INSERT INTO pharmacy_settings
                            (setting_key, setting_value)
                        VALUES (%s, %s)
                        ON DUPLICATE KEY UPDATE
                            setting_value = VALUES(setting_value)
                    """, (key, value))

                connection.commit()

                flash("Settings saved successfully!", "success")

                return redirect(url_for("settings"))

            cursor.execute("""
                SELECT setting_key, setting_value
                FROM pharmacy_settings
            """)

            rows = cursor.fetchall()

            saved_settings = {
                row["setting_key"]: row["setting_value"]
                for row in rows
            }

        defaults = {
            "pharmacy_name": "MediCare Pharmacy",
            "phone": "",
            "email": "",
            "address": "",
            "default_reorder_level": "10",
            "tax_rate": "0"
        }

        defaults.update(saved_settings)

        return render_template(
            "settings.html",
            settings=defaults
        )

    except (ValueError, InvalidOperation) as error:

        connection.rollback()
        flash(str(error), "error")

        return redirect(url_for("settings"))

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==================================================
# RUN APPLICATION
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)
