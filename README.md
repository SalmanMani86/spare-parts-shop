# Shop Manager — AC & Refrigerant Spare Parts

A complete shop management system built for AC and refrigerant spare parts businesses. Manage inventory, sales, purchases, customer credit (udhar), supplier accounts, and generate professional invoices — all from your browser.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Features

### Core Modules

| Module | Description |
|--------|-------------|
| **Dashboard** | Real-time overview — today's sales, monthly totals, low stock alerts, 7-day sales chart |
| **Sales & Invoicing** | Create sales, generate & print invoices, cash/credit/partial payments |
| **Purchase Management** | Record purchases from suppliers, auto-update stock levels |
| **Inventory** | Full product catalog with categories, stock tracking, low stock warnings |
| **Customer Management** | Customer profiles, credit (udhar) tracking, payment history, full ledger |
| **Supplier Management** | Supplier profiles, balance tracking, payment recording, full ledger |
| **Reports** | Sales reports, profit & loss, stock valuation, credit outstanding, supplier dues |
| **Backup & Restore** | Auto-backup every 4 hours, manual backup, one-click restore, Google Drive sync support |

### Special: Wire & Pipe Roll Tracking

Built specifically for shops that sell items by cutting from rolls:

- **Wire rolls** (e.g., 90m rolls) — track each roll individually
- **Copper pipes** (e.g., 15m bundles) — cut and sell any length
- Auto-deducts from the active roll when you sell
- Shows remaining length per roll
- Alerts when a roll is running low (< 5m)

### Invoice Printing

Professional receipt-style invoices optimized for thermal printers (58mm/80mm) and A4 paper. One-click print from the browser.

---

## Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/SalmanMani86/spare-parts-shop.git
cd spare-parts-shop

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

Open your browser at **http://localhost:5000**

### One-Command Start

```bash
./start.sh
```

---

## First-Time Setup

1. **Start the app** — run `python app.py` or `./start.sh`
2. **Go to Settings** — enter your shop name, address, and phone number
3. **Add Categories** — default AC categories are pre-loaded
4. **Add Products** — add your inventory with purchase & selling prices
5. **Add Customers & Suppliers** — for credit tracking
6. **Start Selling!** — click "New Sale" from anywhere

---

## Project Structure

```
spare-parts-shop/
├── app.py                  # Application entry point
├── models.py               # Database models (SQLAlchemy)
├── backup_manager.py       # Auto-backup system
├── requirements.txt        # Python dependencies
├── start.sh                # Quick-start script
├── blueprints/             # Route handlers
│   ├── dashboard.py        # Dashboard & overview
│   ├── products.py         # Product & category management
│   ├── sales.py            # Sales & invoicing
│   ├── purchases.py        # Purchase recording
│   ├── customers.py        # Customer management & credit
│   ├── suppliers.py        # Supplier management & payments
│   ├── reports.py          # Business reports
│   └── settings.py         # Shop settings & backup
├── templates/              # HTML templates (Jinja2)
│   ├── base.html           # Layout with sidebar navigation
│   ├── dashboard.html
│   ├── products/
│   ├── sales/
│   ├── purchases/
│   ├── customers/
│   ├── suppliers/
│   ├── reports/
│   └── settings/
├── data/                   # Database (auto-created)
│   └── shop.db
└── backups/                # Backup files (auto-created)
```

---

## Backup Strategy

Your data is protected with multiple layers:

| Layer | How It Works |
|-------|-------------|
| **Auto-Backup** | Database copied every 4 hours automatically |
| **Manual Backup** | One-click backup from Settings > Backup |
| **Download** | Download any backup file to USB or external drive |
| **Restore** | One-click restore from any backup point |
| **Google Drive Sync** | Place backup folder in Google Drive for automatic cloud sync |

The entire database is a single file (`data/shop.db`) — back it up by simply copying it.

---

## Tech Stack

- **Backend**: Python 3, Flask, Flask-SQLAlchemy
- **Database**: SQLite (zero configuration, single file)
- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript
- **Charts**: Chart.js
- **Font**: Inter (Google Fonts)

---

## Configuration

Edit shop details from **Settings** in the app, or modify `app.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| Port | 5000 | Server port |
| Host | 0.0.0.0 | Accessible from all devices on network |
| Debug | True | Auto-reload on code changes |
| Backup Interval | 4 hours | Auto-backup frequency |

---

## Accessing from Other Devices

The app runs on `0.0.0.0` by default, so any device on the same WiFi/network can access it:

1. Find your computer's IP address (e.g., `192.168.1.5`)
2. On your phone/tablet, open: `http://192.168.1.5:5000`

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
