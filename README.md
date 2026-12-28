# Shop Manager — AC & Refrigerant Spare Parts

A complete shop management system built for AC and refrigerant spare parts businesses. Manage inventory, sales, purchases, customer credit (udhar), supplier accounts, and generate professional invoices — all from your browser, on desktop or mobile.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Mobile](https://img.shields.io/badge/Mobile-Responsive-blue)

---

## Features

### Core Modules

| Module | Description |
|--------|-------------|
| **Dashboard** | Real-time overview — today's & monthly sales/purchases, receivable/payable totals, 7-day sales chart, low stock alerts |
| **Sales & Invoicing** | Create sales with product search, cash/credit payments, generate & print invoices, item-level returns |
| **Purchase Management** | Record purchases from suppliers, auto-update stock levels, auto-create rolls for bulk items |
| **Inventory** | Full product catalog with categories, images, stock tracking, low stock warnings, manual stock adjustment |
| **Customer Management** | Customer profiles, credit (udhar) tracking, payment recording, full ledger history |
| **Supplier Management** | Supplier profiles, balance tracking, payment recording, full ledger history |
| **Reports** | Sales reports, profit & loss by product, stock valuation, credit outstanding, supplier dues — all printable |
| **Backup & Restore** | Auto-backup every 4 hours, manual backup, download, one-click restore |
| **Global Search** | Search across products, customers, suppliers, and invoices from any page (press `/` to focus) |

### Smart Sale Form

The sale screen is designed for speed and profit visibility:

- **Live product search** with images, stock levels, purchase price, sell price, and margin percentage
- **Purchase price column** (in red) shows your cost per item while selling
- **Margin column** shows profit amount and percentage per line — green (20%+) or orange (low margin)
- **Footer totals** show total cost, total selling price, and total profit across all items
- **Roll selection** for bulk/cut items with remaining length display
- **Inline customer creation** — add a new customer without leaving the sale form

### Product Image Upload

- Upload product images (JPG, PNG, WebP, GIF — max 5MB)
- Images displayed as thumbnails in product list, sale form search, and item rows
- UUID-based filenames prevent conflicts
- Change or remove images from product edit page

### Wire & Pipe Roll Tracking

Built specifically for shops that sell items by cutting from rolls:

- **Wire rolls** (e.g., 90m rolls) — track each roll individually
- **Copper pipes** (e.g., 15m bundles) — cut and sell any length
- Auto-deducts from the active roll when you sell
- Shows remaining length per roll
- Alerts when a roll is running low (< 5m)
- Each cut is recorded and linked to the sale for full traceability

### Sale Returns

- Return individual items from any sale
- Stock is automatically restored (piece items and bulk/roll items)
- Customer balance adjusted for credit sales
- Sale total recalculated after return

### Invoice Printing

Professional receipt-style invoices optimized for thermal printers (58mm/80mm) and A4 paper. One-click print from the browser. All report pages also have print buttons.

### Mobile Friendly

- **Fully responsive** — works on phones, tablets, and desktops
- **Mobile bottom navigation** with quick-access tabs (Home, Products, New Sale, Sales, Customers)
- **Floating "New Sale" button** for one-tap sale creation on mobile
- All tables scroll horizontally on small screens
- iPhone safe-area support (notch/home bar)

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
3. **Add Categories** — 11 default AC categories are pre-loaded (Compressors, Capacitors, Thermostats, etc.)
4. **Add Products** — add your inventory with purchase & selling prices, images optional
5. **Add Customers & Suppliers** — for credit/udhar tracking
6. **Start Selling!** — click "New Sale" from anywhere (or press `N` on keyboard)

### Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `/` | Focus global search |
| `N` | Go to New Sale |
| `Esc` | Close search / modals |

---

## Usage Flow

### New Product → Sale Flow

1. **Add Product**: Go to Products → Add Product → Fill name, category, purchase price, selling price, unit type, stock quantity, and optionally upload an image
2. **For bulk items** (wire/pipes): Check "Bulk/Roll Item", then add rolls from the product edit page with total length
3. **Create Sale**: Click New Sale → Search for the product → It shows the image, stock, purchase price, sell price, and margin → Click to add → Adjust quantity/price if needed → Select customer (or walk-in) → Choose Cash or Credit → Complete Sale
4. **Stock auto-updates**: Piece items decrement stock quantity, bulk items cut from the selected roll

### Credit (Udhar) System

1. Create a sale with **Credit** payment type and select a customer
2. The due amount is added to the customer's balance
3. Record payments anytime from the customer's page
4. View full ledger history with debits (purchases) and credits (payments)

---

## Project Structure

```
spare-parts-shop/
├── app.py                  # Application entry point & configuration
├── models.py               # Database models (14 tables)
├── backup_manager.py       # Auto-backup system (background thread)
├── requirements.txt        # Python dependencies
├── start.sh                # Quick-start script
├── blueprints/             # Route handlers (organized by module)
│   ├── dashboard.py        # Dashboard stats & charts
│   ├── products.py         # Product CRUD, categories, image upload, search API
│   ├── sales.py            # Sales, invoicing, returns
│   ├── purchases.py        # Purchase recording
│   ├── customers.py        # Customer management & payments
│   ├── suppliers.py        # Supplier management & payments
│   ├── reports.py          # 5 business reports
│   ├── settings.py         # Shop settings & backup management
│   └── search.py           # Global search API
├── templates/              # HTML templates (Jinja2 + Tailwind CSS)
│   ├── base.html           # Layout: sidebar, mobile nav, global search
│   ├── dashboard.html      # Dashboard with stats & charts
│   ├── products/           # Product list, add, edit, categories
│   ├── sales/              # Sale list, new sale form, invoice, view
│   ├── purchases/          # Purchase list, new purchase form
│   ├── customers/          # Customer list, view/ledger, add, edit
│   ├── suppliers/          # Supplier list, view/ledger, add, edit
│   ├── reports/            # Sales, profit, stock, credit, supplier reports
│   └── settings/           # Shop settings, backup page
├── static/
│   └── uploads/
│       └── products/       # Product images (auto-created, gitignored)
├── data/                   # Database (auto-created, gitignored)
│   └── shop.db
└── backups/                # Backup files (auto-created, gitignored)
```

---

## Backup Strategy

Your data is protected with multiple layers:

| Layer | How It Works |
|-------|-------------|
| **Auto-Backup** | Database copied every 4 hours automatically in background |
| **Manual Backup** | One-click backup from Settings → Backup |
| **Download** | Download any backup file to USB or external drive |
| **Restore** | One-click restore from any backup point |
| **Retention** | Keeps last 30 backups, automatically deletes older ones |

The entire database is a single file (`data/shop.db`) — back it up by simply copying it.

---

## Accessing from Other Devices

### Same WiFi (Instant)

The app runs on `0.0.0.0:5000` by default, so any device on the same WiFi/network can access it:

1. Find your computer's IP address (e.g., `192.168.0.125`)
2. On your phone/tablet, open: `http://192.168.0.125:5000`
3. The mobile-optimized UI with bottom navigation makes it feel like a native app

### From Anywhere (Cloudflare Tunnel — Free)

For access outside your WiFi, set up a Cloudflare Tunnel to get a public HTTPS URL.

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| **Backend** | Python 3, Flask, Flask-SQLAlchemy |
| **Database** | SQLite (zero configuration, single file, ~76KB) |
| **Frontend** | HTML5, Tailwind CSS (CDN), Vanilla JavaScript |
| **Charts** | Chart.js |
| **Font** | Inter (Google Fonts) |
| **UI Theme** | Light theme, indigo brand colors, modern rounded design |

### Performance

- **~20MB RAM** usage
- **<100ms** response times
- **0% CPU** when idle
- Runs on any PC, including older machines

---

## Configuration

Edit shop details from **Settings** in the app, or modify `app.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| Port | 5000 | Server port |
| Host | 0.0.0.0 | Accessible from all devices on network |
| Debug | True | Auto-reload on code changes |
| Backup Interval | 4 hours | Auto-backup frequency |
| Max Upload | 5 MB | Maximum product image file size |

---

## Database Models

| Model | Purpose |
|-------|---------|
| `ShopSettings` | Shop name, address, phone |
| `Category` | Product categories (11 defaults) |
| `Product` | Inventory items with prices, images, stock |
| `Roll` | Individual wire/pipe rolls with remaining length |
| `RollCut` | Each cut from a roll, linked to sale items |
| `Customer` | Customer profiles with credit balance |
| `Supplier` | Supplier profiles with payable balance |
| `Sale` | Sale records with payment info |
| `SaleItem` | Line items per sale |
| `Purchase` | Purchase records from suppliers |
| `PurchaseItem` | Line items per purchase |
| `CustomerPayment` | Payment receipts from customers |
| `SupplierPayment` | Payments made to suppliers |
| `BackupLog` | Backup history |

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
