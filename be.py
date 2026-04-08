from flask import Flask
from flask import render_template, request, redirect, url_for
import sqlite3
import json
import os

app = Flask(__name__)

# initialize db
conn = sqlite3.connect("initial.db")
cursor = conn.cursor()
with open("initial_db.sql", "r") as f:
    initial_db_str = f.read()
    cursor.executescript(initial_db_str)
conn.commit()
conn.close()

# insert data
conn = sqlite3.connect("initial.db")
cursor = conn.cursor()
cursor.execute(
    """
    INSERT OR IGNORE INTO facility (name, location) VALUES 
    ('HN', 'Ha Noi'),
    ('DN', 'Da Nang'),
    ('HCM', 'Ho Chi Minh');
    """
)

conn.commit()
cursor.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/q0")
def q0():
    conn = sqlite3.connect("initial.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT * FROM facility;
        """
    )
    rows = cursor.fetchall()
    data = [dict(row) for row in rows]
    keys = list(data[0].keys())
    cursor.close()
    return render_template("q0.html", data=data, keys=keys)

@app.route("/q1")
def q1():
    conn = sqlite3.connect("initial.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    count_supplier = cursor.execute("SELECT COUNT(*) FROM supplier").fetchone()[0]
    if count_supplier == 0:
        suppliers = [
            ("North", "Ha Noi"),
            ("Central", "Da Nang"),
            ("South", "Ho Chi Minh"),
        ]
        cursor.executemany(
            """
            INSERT OR IGNORE INTO supplier (name, location) VALUES (?, ?);
            """,
            suppliers,
        )

    supplier_map = {
        row["name"]: row["id"]
        for row in cursor.execute("SELECT id, name FROM supplier").fetchall()
    }

    count_product = cursor.execute("SELECT COUNT(*) FROM product").fetchone()[0]
    if count_product == 0:
        products = [
            ("APW", "Watch", supplier_map["North"]),
            ("APW Pro", "Watch", supplier_map["North"]),
            ("AA", "CPU", supplier_map["Central"]),
            ("AAM", "CPU", supplier_map["Central"]),
            ("VNM", "Milk", supplier_map["South"]),
            ("TH", "Milk", supplier_map["South"]),
        ]
        cursor.executemany(
            """
            INSERT OR IGNORE INTO product (name, category_name, supplier_id) VALUES (?, ?, ?);
            """,
            products,
        )

    facility_map = {
        row["name"]: row["id"]
        for row in cursor.execute("SELECT id, name FROM facility").fetchall()
    }
    product_map = {
        row["name"]: row["id"]
        for row in cursor.execute("SELECT id, name FROM product").fetchall()
    }

    count_warehouse = cursor.execute("SELECT COUNT(*) FROM warehouse").fetchone()[0]
    if count_warehouse == 0:
        warehouses = [
            (facility_map["HN"], product_map["VNM"], 100, "2026-03-01", "2026-06-01"),
            (facility_map["HN"], product_map["TH"], 200, "2026-03-01", "2026-06-01"),
            (facility_map["HCM"], product_map["VNM"], 200, "2026-03-01", "2026-06-01"),
            (facility_map["HCM"], product_map["TH"], 100, "2026-03-01", "2026-06-01"),
            (facility_map["DN"], product_map["VNM"], 500, "2025-09-01", "2026-01-01"),
            (facility_map["DN"], product_map["VNM"], 100, "2026-02-01", "2026-05-01"),
        ]
        cursor.executemany(
            """
            INSERT INTO warehouse (facility_id, product_id, quantity, import_date, exp_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            warehouses,
        )

    count_consumption = cursor.execute("SELECT COUNT(*) FROM consumption").fetchone()[0]
    if count_consumption == 0:
        consumptions = [
            (facility_map["HN"], product_map["VNM"], 50, "2026-03-01"),
            (facility_map["HN"], product_map["TH"], 50, "2026-03-01"),
            (facility_map["HCM"], product_map["VNM"], 50, "2026-04-01"),
            (facility_map["HCM"], product_map["TH"], 50, "2026-04-01"),
            (facility_map["DN"], product_map["VNM"], 200, "2025-11-01"),
            (facility_map["DN"], product_map["VNM"], 300, "2026-04-01"),
            (facility_map["DN"], product_map["VNM"], 50, "2025-12-01"),
        ]
        cursor.executemany(
            """
            INSERT INTO consumption (facility_id, product_id, quantity, order_date)
            VALUES (?, ?, ?, ?)
            """,
            consumptions,
        )
    conn.commit()

    #Query data
    facilities = cursor.execute("SELECT * FROM facility").fetchall()
    suppliers = cursor.execute("SELECT * FROM supplier").fetchall()
    products = cursor.execute("SELECT * FROM product").fetchall()
    warehouses = cursor.execute("SELECT * FROM warehouse").fetchall()
    consumptions = cursor.execute("SELECT * FROM consumption").fetchall()

    conn.close()
    return render_template(
        "q1.html",
        facilities=facilities,
        suppliers=suppliers,
        products=products,
        warehouses=warehouses,
        consumptions=consumptions
    )

@app.route("/q2", methods=["GET", "POST"])
def q2():
    conn = sqlite3.connect("initial.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    msg = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        location = request.form.get("location", "").strip()
        if not name or not location:
            msg = "Please fill in all fields"   
        else:
            existing = cursor.execute(
                """
                SELECT * FROM facility WHERE lower(trim(name)) = lower(trim(?)) AND lower(trim(location)) = lower(trim(?));
                """, (name, location)
            ).fetchone()

            if existing:
                msg = "Facility already exists"
            else:
                cursor.execute(
                    """
                    INSERT INTO facility (name, location) VALUES (?, ?);
                    """, (name, location)
                )
                conn.commit()
                msg = "Facility added successfully"
    
    facilities = cursor.execute("SELECT * FROM facility").fetchall()
    conn.close()
    return render_template("q2.html", facilities=facilities, msg=msg)

@app.route("/q3", methods=["GET", "POST"])
def q3():
    conn = sqlite3.connect("initial.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get date from form, default to 2026-04-01 if not provided
    ref_date = request.form.get("ref_date", "2026-04-01") if request.method == "POST" else request.args.get("ref_date", "2026-04-01")

    result = cursor.execute(
    """
        WITH warehouse_batches AS (
            SELECT
                w.id,
                w.facility_id,
                w.product_id,
                w.quantity AS import_quantity,
                w.import_date,
                w.exp_date,
                LEAD(w.import_date) OVER (
                    PARTITION BY w.facility_id, w.product_id
                    ORDER BY w.import_date, w.id
                ) AS next_import_date
            FROM warehouse w
            WHERE w.import_date <= ?
        ),
        batch_orders AS (
            SELECT
                wb.id,
                wb.facility_id,
                wb.product_id,
                wb.import_quantity,
                wb.import_date,
                wb.exp_date,
                wb.next_import_date,
                COALESCE(SUM(c.quantity), 0) AS order_quantity
            FROM warehouse_batches wb
            LEFT JOIN consumption c
                ON c.facility_id = wb.facility_id
            AND c.product_id = wb.product_id
            AND c.order_date >= wb.import_date
            AND c.order_date <= ?
            AND (
                    wb.next_import_date IS NULL
                    OR c.order_date < wb.next_import_date
            )
            GROUP BY
                wb.id,
                wb.facility_id,
                wb.product_id,
                wb.import_quantity,
                wb.import_date,
                wb.exp_date,
                wb.next_import_date
        ),
        batch_result AS (
            SELECT
                f.name AS facility,
                p.name AS product,
                s.name AS supplier,
                CASE
                    WHEN bo.exp_date >= ?
                        THEN bo.import_quantity - bo.order_quantity
                    ELSE 0
                END AS remain_quantity,
                CASE
                    WHEN bo.exp_date < ?
                        THEN
                            CASE
                                WHEN bo.import_quantity - bo.order_quantity > 0
                                    THEN bo.import_quantity - bo.order_quantity
                                ELSE 0
                            END
                    ELSE 0
                END AS overdue_quantity
            FROM batch_orders bo
            JOIN facility f ON f.id = bo.facility_id
            JOIN product p ON p.id = bo.product_id
            JOIN supplier s ON s.id = p.supplier_id
        ),
        final_result AS (
            SELECT
                facility,
                product,
                supplier,
                SUM(remain_quantity) AS remain_quantity,
                SUM(overdue_quantity) AS overdue_quantity
            FROM batch_result
            GROUP BY facility, product, supplier
        )
        SELECT
            facility,
            product,
            supplier,
            remain_quantity,
            overdue_quantity,
            CASE
                WHEN remain_quantity < 100 THEN 'Yes'
                ELSE 'No'
            END AS need_import
        FROM final_result
        ORDER BY
            CASE facility
                WHEN 'HN' THEN 1
                WHEN 'HCM' THEN 2
                WHEN 'DN' THEN 3
                ELSE 4
            END,
            product
        """,
        (ref_date, ref_date, ref_date, ref_date)
    ).fetchall()

    conn.close()
    return render_template("q3.html", result=result, ref_date=ref_date)

@app.route("/q4")
def q4():
    export_path = os.path.join(os.getcwd(), "exports")
    print(f"Export path: {export_path}")
    os.makedirs(export_path, exist_ok=True)

    conn = sqlite3.connect("initial.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    tables = ["facility", "supplier", "product", "warehouse", "consumption"]
    export_summary = {}
    all_data = {}

    for table in tables:
        rows = cursor.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
        data = [dict(row) for row in rows]
        all_data[table] = data

        keys = list(data[0].keys()) if data else []
        file_path = os.path.join(export_path, f"{table}.json")

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

        export_summary[table] = {
            "num_rows": len(data),
            "columns": keys,
            "file_path": file_path
        }

    all_data_path = os.path.join(export_path, "all_data.json")
    with open(all_data_path, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=4)

    conn.close()

    return render_template(
        "q4.html",
        export_path=export_path,
        export_summary=export_summary,
        all_data_path=all_data_path
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)