from flask import Flask, jsonify
import sqlite3, os
from utils import fetch_all_countries

app = Flask(__name__)

# ----------------- CONFIG -----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "countries.db")

# ----------------- DATABASE -----------------
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS countries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            capital TEXT,
            population INTEGER,
            area REAL,
            region TEXT,
            flag TEXT
        )
    """)
    conn.commit()
    conn.close()

def populate_db():
    countries_data = fetch_all_countries()
    if not countries_data:
        print("No countries fetched. DB not populated.")
        return

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM countries")  # Clear old data

    for c in countries_data:
        name = c['name']['common'] if isinstance(c['name'], dict) else c['name']
        capital_list = c.get('capital')
        capital = capital_list[0] if capital_list else 'N/A'
        population = c.get('population', 0)
        area = c.get('area', 0)
        region = c.get('region', 'N/A')
        flags = c.get('flags', {})
        flag = flags.get('png') or flags.get('svg') or 'https://upload.wikimedia.org/wikipedia/commons/a/ac/No_image_available.svg'

        cursor.execute("""
            INSERT OR IGNORE INTO countries (name, capital, population, area, region, flag)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, capital, population, area, region, flag))

    conn.commit()
    conn.close()
    print(f"Inserted {len(countries_data)} countries into DB")

# ----------------- INIT -----------------
init_db()
populate_db()

# ----------------- ROUTES -----------------
@app.route("/")
def home():
    return jsonify({"message": "Countries API running!"})

@app.route("/countries")
def get_countries():
    conn = get_db_connection()
    countries = conn.execute("SELECT * FROM countries").fetchall()
    conn.close()
    return jsonify([dict(c) for c in countries])

@app.route("/countries/<name>")
def get_country(name):
    conn = get_db_connection()
    country = conn.execute("SELECT * FROM countries WHERE UPPER(name)=UPPER(?)", (name,)).fetchone()
    conn.close()
    if not country:
        return jsonify({"error": "Country not found"}), 404
    return jsonify(dict(country))

# ----------------- DASHBOARD -----------------
@app.route("/dashboard")
def dashboard_view():
    conn = get_db_connection()
    countries = conn.execute("SELECT * FROM countries").fetchall()
    conn.close()

    total_countries = len(countries)
    largest_population = max(countries, key=lambda x: x['population'])
    largest_area = max(countries, key=lambda x: x['area'])

    # Prepare chart data
    regions = {}
    for c in countries:
        regions[c['region']] = regions.get(c['region'], 0) + 1
    region_labels = list(regions.keys())
    region_counts = list(regions.values())

    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Countries Dashboard</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
        <link rel="stylesheet" href="https://cdn.datatables.net/1.13.6/css/jquery.dataTables.min.css">
        <script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
        <script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body {{ padding: 20px; }}
            table img {{ width: 40px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1 class="mb-4">🌍 Countries Dashboard</h1>

            <div class="row mb-4">
                <div class="col-md-4">
                    <div class="card text-white bg-primary mb-3">
                        <div class="card-body">
                            <h5 class="card-title">Total Countries</h5>
                            <p class="card-text">{total_countries}</p>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card text-white bg-success mb-3">
                        <div class="card-body">
                            <h5 class="card-title">Largest Population</h5>
                            <p class="card-text">{largest_population['name']} ({largest_population['population']})</p>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card text-white bg-warning mb-3">
                        <div class="card-body">
                            <h5 class="card-title">Largest Area</h5>
                            <p class="card-text">{largest_area['name']} ({largest_area['area']} km²)</p>
                        </div>
                    </div>
                </div>
            </div>

            <div class="row mb-5">
                <div class="col-md-6">
                    <canvas id="regionChart"></canvas>
                </div>
                <div class="col-md-6">
                    <canvas id="bubbleChart"></canvas>
                </div>
            </div>

            <h3>Countries Table</h3>
            <div class="mb-3">
                <label for="regionFilter" class="form-label">Filter by Region:</label>
                <select id="regionFilter" class="form-select w-auto">
                    <option value="">All Regions</option>
    """
    regions_set = sorted(set(c['region'] for c in countries))
    for r in regions_set:
        html += f"<option value='{r}'>{r}</option>"

    html += """
                </select>
            </div>
            <table id="countriesTable" class="display table table-striped table-bordered">
                <thead class="table-dark">
                    <tr>
                        <th>Flag</th>
                        <th>Name</th>
                        <th>Capital</th>
                        <th>Population</th>
                        <th>Area (km²)</th>
                        <th>Region</th>
                    </tr>
                </thead>
                <tbody>
    """

    for c in countries:
        flag_html = f"<img src='{c['flag']}'>" if c['flag'] else "🏳️"
        html += f"<tr><td>{flag_html}</td><td>{c['name']}</td><td>{c['capital']}</td><td>{c['population']}</td><td>{c['area']}</td><td>{c['region']}</td></tr>"

    html += """
                </tbody>
            </table>
        </div>

        <script>
        $(document).ready(function() {
            var table = $('#countriesTable').DataTable({ pageLength: 25 });

            // Region filter
            $('#regionFilter').on('change', function(){
                var val = $(this).val();
                table.column(5).search(val ? '^'+val+'$' : '', true, false).draw();
            });
        });

        // Region bar chart
        const ctx = document.getElementById('regionChart').getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: """ + str(region_labels) + """,
                datasets: [{
                    label: '# of Countries by Region',
                    data: """ + str(region_counts) + """,
                    backgroundColor: 'rgba(54, 162, 235, 0.6)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1
                }]
            },
            options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
        });

        // Bubble chart: Area vs Population
        const ctx2 = document.getElementById('bubbleChart').getContext('2d');
        new Chart(ctx2, {
            type: 'bubble',
            data: {
                datasets: [
    """
    for c in countries:
        html += f"""{{ label: '{c['name']}', data: [{{x: {c['area']}, y: {c['population']}, r: {max(3, c['population']/50000000)}}}], backgroundColor: 'rgba(255,99,132,0.5)' }},\n"""

    html += """
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    x: { title: { display: true, text: 'Area (km²)' } },
                    y: { title: { display: true, text: 'Population' } }
                }
            }
        });
        </script>
    </body>
    </html>
    """

    return html

# ----------------- RUN -----------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("🚀 Flask app is running...")
    app.run(host="0.0.0.0", port=port)