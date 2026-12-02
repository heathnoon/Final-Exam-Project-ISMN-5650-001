import os
from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import math
from dotenv import load_dotenv
from database import init_db, get_db_connection

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

# Initialize database
init_db()


@app.route("/")
def dashboard():
    conn = get_db_connection()

    equipment = conn.execute(
        "SELECT * FROM equipment"
    ).fetchall()

    conn.close()

    total_equipment = len(equipment)

    fmc = sum(1 for vehicle in equipment
              if vehicle["status"] == "FMC")

    nmc = sum(1 for vehicle in equipment
              if vehicle["status"] == "NMC")

    readiness = round(
        (fmc / total_equipment) * 100, 1
    ) if total_equipment > 0 else 0

    return render_template(
        "dashboard.html",
        equipment=equipment,
        total_equipment=total_equipment,
        fmc=fmc,
        nmc=nmc,
        readiness=readiness
    )

@app.route("/equipment")
def equipment():
    conn = get_db_connection()

    vehicles = conn.execute(
        "SELECT * FROM equipment ORDER BY bumper_number"
    ).fetchall()

    conn.close()

    return render_template(
        "equipment.html",
        vehicles=vehicles
    )


@app.route("/equipment/add", methods=["GET", "POST"])
@app.route("/equipment/<int:equipment_id>/edit", methods=["GET", "POST"])
def add_equipment(equipment_id=None):
    vehicle = None

    if equipment_id is not None:
        conn = get_db_connection()

        vehicle = conn.execute(
            "SELECT * FROM equipment WHERE id = ?",
            (equipment_id,)
        ).fetchone()

        conn.close()

        if vehicle is None:
            flash("Equipment not found.", "error")
            return redirect(url_for("equipment"))

    if request.method == "POST":

        bumper_number = request.form.get("bumper_number", "").strip().upper()
        vehicle_type = request.form.get("vehicle_type", "")
        model = request.form.get("model", "").strip().upper()
        nsn = request.form.get("nsn", "").strip()
        serial_number = request.form.get("serial_number", "").strip()
        status = request.form.get("status", "Not assessed")

        # Validate required fields
        if not bumper_number or not model:
            flash("Bumper number and model are required.", "error")
            return render_template("add_equipment.html", vehicle=vehicle)

        # Validate equipment type
        if vehicle_type not in ["HMMWV", "LMTV", "HEMTT", "Crane", "Other"]:
            flash("Invalid equipment type.", "error")
            return render_template("add_equipment.html", vehicle=vehicle)

        # Validate status
        if status not in ["FMC", "NMC", "Not assessed"]:
            flash("Invalid equipment status.", "error")
            return render_template("add_equipment.html", vehicle=vehicle)

        # Validate mileage and operating hours
        try:
            mileage = int(request.form.get("mileage") or 0)
            operating_hours = float(request.form.get("operating_hours") or 0)

            if mileage < 0 or operating_hours < 0:
                raise ValueError

            if not math.isfinite(operating_hours):
                raise ValueError

        except ValueError:
            flash("Mileage and operating hours must be valid non-negative numbers.", "error")
            return render_template("add_equipment.html")

        conn = get_db_connection()

        try:
            if equipment_id is None:

                conn.execute("""
                    INSERT INTO equipment (
                        bumper_number,
                        vehicle_type,
                        model,
                        nsn,
                        serial_number,
                        mileage,
                        operating_hours,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    bumper_number,
                    vehicle_type,
                    model,
                    nsn,
                    serial_number,
                    mileage,
                    operating_hours,
                    status
                ))

            else:

                conn.execute("""
                    UPDATE equipment
                    SET bumper_number = ?,
                        vehicle_type = ?,
                        model = ?,
                        nsn = ?,
                        serial_number = ?,
                        mileage = ?,
                        operating_hours = ?,
                        status = ?
                    WHERE id = ?
                """, (
                    bumper_number,
                    vehicle_type,
                    model,
                    nsn,
                    serial_number,
                    mileage,
                    operating_hours,
                    status,
                    equipment_id
                ))

            conn.commit()

        except sqlite3.IntegrityError:
            flash("That bumper number already exists.", "error")
            return render_template("add_equipment.html", vehicle=vehicle)

        finally:
            conn.close()

        if equipment_id is None:
            flash("Equipment registered successfully.", "success")
        else:
            flash("Equipment updated successfully.", "success")

        return redirect(url_for("equipment"))

    return render_template("add_equipment.html")

if __name__ == "__main__":
    app.run(
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG") == "1"
    )