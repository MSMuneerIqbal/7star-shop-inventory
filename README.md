# Battery Shop - POS System

A comprehensive Point of Sale (POS) system for laptop battery shops, built with Python and PySide6. Designed for local customer sales with professional bill generation, advanced stock management, Excel import/export, and comprehensive audit reporting.

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Installation](#installation)
- [Usage Guide](#usage-guide)
- [File Documentation](#file-documentation)
- [Building Executable](#building-executable)
- [Customization](#customization)

---

## Features

### 🔋 Stock Management

- **Add Stock**: Add new battery products with model, brand, type (New/Branded/Other/Charger/Storage.D), placement (Internal/External), physical location, price, and quantity
- **Smart Duplicate Handling**: Automatically detects existing products (matching model + brand + type + placement) and adds to quantity instead of creating duplicates
- **Update Stock**: Modify existing product details and quantities with quick add/remove buttons
- **Delete Stock**: Remove products from inventory
- **Low Stock Alert**: Highlights products below threshold in red on main table
- **Advanced Filtering**: Filter by brand, type, placement with real-time search
- **Excel Import**: Bulk import products from Excel files with preview and validation
- **Stock Restoration**: Deleting a bill automatically restores the items to inventory

### 📒 Khata System (Credit Management)

- **Permanent Customers**: Manage frequent buyers/dealers with stored details (Phone, Address).
- **Credit Sales**: Create bills directly linked to customer accounts ("Khata" mode).
- **Invoice Selection**: Add items to existing invoices or create new ones with status icons (✅ Paid, ⏳ Partial, ❌ Due)
- **Bills Search & Filter**: Search by bill number, filter by status (Due/Partial/Paid)
- **View Invoice**: See all items in an invoice with "Date Added" column showing when each item was added
- **Item Date Tracking**: Track which product was bought on which day within an invoice
- **Ledger Management**: Track Bills (Debit) and Payments (Credit) in a unified ledger.
- **Balance Tracking**: Real-time "Net Balance" calculation (Green = Clear, Red = Due).
- **Advance Payment**: Auto-apply advance payments to new invoices, adjust advance to unpaid bills
- **Statements**: Generate detailed PDF Account Statements for any date range with logo.
- **Simple Slip**: Quick PDF with only Total Bill, Total Paid, and Pending Amount (no transaction history - ideal for long-term customers)
- **Bulk Operations**:
  - Bulk Print bills
  - Bulk Report generation for selected bills (with item dates)
- **Payment History**: Record partial or full payments with descriptions.
- **PDF/Print with Dates**: All printed bills and PDFs show date column for each item
- **Clean Bill Output**: Simplified pending summary (just total, no detailed table)

### 🧾 Billing System

- **New Bill**: Create professional customer bills with multiple items
- **User Name**: Enter user/salesperson name (shown on invoice)
- **Battery Products**: Select from inventory with automatic stock deduction
- **Custom Items**: Add non-battery items (accessories, services, chargers) with custom name, description, and price
- **Bill Preview**: Preview bill with shop logo and professional formatting before printing
- **Professional PDF Bills**: Generate A5 size PDF bills with:
  - Shop logo on left side
  - Colored headers and professional table layout
  - Complete product details with brand and placement
  - Automatic print or save functionality
- **Text Format**: Also saves plain text receipt for backup
- **Discount**: Apply discount to bills
- **Payment Methods**: Cash, Card, Online options
- **Automatic Bill Numbering**: Format: W-Bill-0001 (Walk-in), K-Bill-0001 (Khata)

### 📊 Reports & Audit

#### Day-Book (Sales Audit)

- **Unified Reporting**: Includes BOTH Regular Cash Bills and Khata (Credit) Bills.
- **Payment Method Filter**: Filter by All, Cash, Card, Online, or Khata payments
- Date filtering: Today, Yesterday, This Week, This Month, Custom Range
- Comprehensive metrics:
  - Total bills generated
  - Total items sold
  - Total sales amount (filtered by payment type)
- Detailed transaction view with:
  - Bill number, customer details (Name/Phone)
  - Product model, placement
  - Quantity, price, total
  - Payment method (Cash / Card / Online / Khata Status)
- **Excel Export** with logo, colored headers, and professional formatting
- Delete bill functionality (for regular bills; Khata bills managed in Khata section)

#### Stock-In Report (Current Inventory)

- Real-time inventory overview
- Summary metrics:
  - Total products in stock
  - Total quantity available
  - Low stock items count
  - Total inventory value
- Detailed product listing with:
  - Model, brand, type, placement
  - Current quantity and price
  - Stock value calculation
  - Low stock status highlighting
- **Excel Export** with professional formatting

#### Low Stock Report

- Quick view of items below threshold
- Color-coded alerts
- Direct access for restocking

#### Warranty Items (Bill Back)

- Track returned items under warranty
- **Bill Back for Walk-in Customers**: Return items from Bill History, restock inventory only
- **Bill Back for Khata Customers**: Return items from Khata dialog, restock inventory, deduct from customer dues
- Record customer details and return reason
- Manage warranty claims and replacements
- Professional PDF export with consistent header layout
- Text wrapping in all columns (no overlapping data)

### 📥 Excel Import System

- **Bulk Import**: Import multiple products from Excel files
- **Smart Validation**:
  - Required columns: Model, Brand, Type, Placement
  - Optional columns: Quantity, Price, Low Stock Threshold
  - Data type validation (numeric values, allowed types)
  - Value validation (Type must be New/Branded, Placement must be Internal/External)
- **Preview Before Import**:
  - Shows NEW vs UPDATE status for each row
  - Color-coded: Green for NEW items, Yellow for UPDATE
  - Summary counts: Total, NEW, UPDATE
- **Smart Matching**:
  - Case-insensitive matching on model and brand
  - Matches on: model + brand + type + placement
  - Quantities are ADDED to existing stock (not replaced)
  - Prices are updated for existing products
- **Error Handling**:
  - Row-level validation with skip on error
  - Detailed error reporting
  - Continue import even if some rows fail
- **Import Summary**: Shows detailed results after import

---

## Tech Stack

- **Python 3.10+**
- **PySide6** (Qt 6) - Modern GUI framework
- **SQLAlchemy 2.0+** - ORM for database operations
- **SQLite** - File-based database (battery_shop.db)
- **openpyxl 3.1+** - Excel file import/export with images
- **reportlab 4.0+** - Professional PDF generation
- **PyInstaller 6.0+** - Standalone executable builder

---

## Project Structure

```
7star-shop-inventory/
│
├── app.py                          # Main application entry point with login
├── config.py                       # Shop configuration (name, address, mobile, colors)
├── exe.py                          # Build script for creating executable
├── requirements.txt                # Python dependencies
├── battery_shop.db                 # SQLite database (auto-created)
│
├── database/
│   ├── db.py                       # Database connection and session setup
│   └── models.py                   # SQLAlchemy models (Product, Stock, Bill, KhataBill, Customer)
│
├── windows/
│   ├── main_window.py              # Main POS window with stock table
│   ├── bill_dialog.py              # Create new bill dialog
│   ├── bill_preview.py             # Bill preview with logo (GUI)
│   ├── bill_printer.py             # PDF and text bill generator (A5 size)
│   ├── bill_history.py             # View and search bill history
│   ├── day_book.py                 # Sales audit report with Excel export
│   ├── stock_in_report.py          # Current inventory report with Excel export
│   ├── stock_out_report.py         # Stock out report with Excel export
│   ├── low_stock_report.py         # Low stock alert report
│   ├── bill_back.py                # Warranty returns management
│   ├── excel_import_dialog.py      # Excel import with preview and validation
│   ├── customer_khata_dialog.py    # Customer khata/credit management
│   ├── permanent_customer_dialog.py # Permanent customer management
│   ├── khata_pdf_generator.py      # Khata PDF statement generator
│   └── admin_auth.py               # Admin authentication for sensitive operations
│
├── icons/
│   ├── logo.png                    # Shop logo (used in bills and reports)
│   └── 7star.ico                   # Application icon
│
└── bills/                          # Auto-generated bill files
    └── W-Bill-0001.pdf             # Professional PDF bills (W=Walk-in, K=Khata)
```

---

## Database Schema

### Products Table

Stores battery product information.

| Column     | Type        | Description                                              |
| ---------- | ----------- | -------------------------------------------------------- |
| id         | Integer     | Primary key (auto-increment)                             |
| model      | String(100) | Battery model name (e.g., AGS-100, Phoenix-150)          |
| brand      | String(50)  | Brand name (e.g., AGS, Phoenix, Osaka)                   |
| type       | String(20)  | Product type: New, Branded, Other, Charger, Storage.D    |
| placement  | String(20)  | Battery placement: Internal (INT), External (EXT), Other |
| location   | String(100) | Physical storage location (displayed as "BOX")           |
| price      | Float       | Selling price in Rs.                                     |
| date_added | DateTime    | Product creation timestamp                               |

**Relationships**: One-to-Many with Stock and BillItems

### Stock Table

Tracks inventory quantities for each product.

| Column              | Type     | Description                  |
| ------------------- | -------- | ---------------------------- |
| id                  | Integer  | Primary key (auto-increment) |
| product_id          | Integer  | Foreign key to products.id   |
| quantity            | Integer  | Current available quantity   |
| low_stock_threshold | Integer  | Alert threshold (default: 5) |
| last_updated        | DateTime | Last stock update timestamp  |

**Relationships**: Many-to-One with Product

### Bills Table

Stores customer bill header information.

| Column         | Type        | Description                                     |
| -------------- | ----------- | ----------------------------------------------- |
| id             | Integer     | Primary key (auto-increment)                    |
| bill_number    | String(50)  | Unique bill number (W-Bill-NNNN or K-Bill-NNNN) |
| customer_name  | String(100) | Customer name (required)                        |
| customer_phone | String(20)  | Customer phone number (required)                |
| total_amount   | Float       | Subtotal before discount                        |
| discount       | Float       | Discount amount (default: 0)                    |
| net_amount     | Float       | Final amount after discount                     |
| payment_method | String(20)  | Payment method: Cash, Card, Online              |
| created_date   | DateTime    | Bill creation timestamp                         |

**Relationships**: One-to-Many with BillItems

### BillItems Table

Stores individual line items for each bill.

| Column      | Type        | Description                                            |
| ----------- | ----------- | ------------------------------------------------------ |
| id          | Integer     | Primary key (auto-increment)                           |
| bill_id     | Integer     | Foreign key to bills.id                                |
| product_id  | Integer     | Foreign key to products.id (nullable for custom items) |
| model       | String(100) | Product/item model name                                |
| brand       | String(50)  | Brand name                                             |
| placement   | String(20)  | Placement type (INT/EXT/N/A)                           |
| quantity    | Integer     | Quantity sold                                          |
| price       | Float       | Unit price at time of sale                             |
| total       | Float       | Line total (quantity × price)                          |
| is_custom   | Integer     | 1 for custom items, 0 for inventory products           |
| description | String(200) | Description for custom items                           |

**Relationships**: Many-to-One with Bill and Product

**Unique Constraint**: bill_id + product_id (prevents duplicate items in same bill)

---

## Installation

### Prerequisites

- Python 3.10 or higher
- Windows OS (for printer support and executable build)

### Setup Steps

1. **Clone or download** the repository

2. **Create virtual environment**:

   ```bash
   python -m venv .venv
   ```

3. **Activate virtual environment**:

   ```bash
   # Windows
   .venv\Scripts\activate

   # Linux/Mac
   source .venv/bin/activate
   ```

4. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

   Or using uv (faster):

   ```bash
   pip install uv
   uv pip install -r requirements.txt
   ```

5. **Run the application**:
   ```bash
   python app.py
   ```

The database will be automatically created on first run.

---

## Usage Guide

### Login Credentials

- **Username**: `admin`
- **Password**: `7star`

> **Note**: Login is currently disabled in development mode (commented in app.py lines 188-190). Uncomment to enable authentication.

### Main Window Overview

The main window displays:

- **Header**: Shop logo and name with gradient background
- **Summary Bar**: Total products, total quantity, total stock value
- **Action Buttons**: Add/Update/Delete stock, Reports, New Bill, Import Excel
- **Filters**: Brand, Type, Placement dropdowns
- **Search**: Real-time search across model, brand, type, placement
- **Stock Table**: Product listings with low stock highlighting (red)

### Adding Stock

**Manual Entry:**

1. Click **"➕ Add Stock"**
2. Fill in the form:
   - Model: Battery model (e.g., AGS-100)
   - Brand: Brand name (e.g., AGS)
   - Type: Select from dropdown (New/Branded/Other/Charger/Storage.D)
   - Placement: Select INT/EXT/Other
   - BOX: Physical storage location (optional) (e.g., Shelf A, Counter 1)
   - Quantity: Number of units
   - Price: Selling price in Rs.
   - Low Stock Alert: Threshold for low stock warning (default: 5)
3. Click **"💾 Save"**

**Smart Behavior**: If product exists (same model + brand + type + placement):

- Quantity is ADDED to existing stock
- Price is UPDATED
- Shows confirmation with old and new quantities

**Excel Import:**

1. Click **"📥 Import Excel"**
2. Prepare Excel file with columns:
   - Required: Model, Brand, Type, Placement
   - Optional: Quantity, Price, Low Stock Threshold
3. Browse and select your Excel file
4. Review the preview table (Green = NEW, Yellow = UPDATE)
5. Click **"✓ Verify & Import"**
6. View import summary

### Updating Stock

1. Select a product from the table
2. Click **"✏️ Update Stock"**
3. Modify any fields
4. Use **Quick Add/Remove** buttons for fast quantity adjustments
5. Click **"💾 Save"**

### Creating a Bill

1. Click **"🧾 New Bill"**
2. **Enter Customer Details**:
   - Customer Name (required)
   - Customer Phone (required)
3. **Add Products**:
   - Click on a product in the left table
   - Adjust quantity
   - Click **"Add to Cart"** or double-click product
4. **Add Custom Items** (optional):
   - Enter item name and price
   - Add optional description
   - Click **"Add Custom Item"**
5. **Apply Discount** (optional):
   - Enter discount amount in Rs.
6. **Select Payment Method**: Cash/Card/Online
7. Click **"💳 Generate Bill"**
8. **Preview the Bill**:
   - Review professional formatted bill with logo
   - Click **"Save as PDF"** to save without printing
   - Click **"Print"** to print (or open PDF if no printer)
   - Click **"Close"** to return

### Viewing Reports

#### Day-Book (Sales Audit)

1. Click **"📤 Day-Book"**
2. Select date range:
   - Quick filters: Today, Yesterday, This Week, This Month
   - Or use Custom Date Range
3. Click **"🔍 Load Report"**
4. View summary: Total bills, items sold, sales, discounts, net sales
5. Browse detailed transactions
6. Click **"📊 Export to Excel"** for audit file
7. Click **"🗑️ Delete Bill"** to remove incorrect bills

#### Stock-In Report (Current Inventory)

1. Click **"📥 Stock-In Report"**
2. View summary: Total products, quantity, low stock count, total value
3. Browse product details with stock values
4. Low stock items shown in red
5. Click **"📊 Export to Excel"** for inventory file

#### Low Stock Report

1. Click **"⚠️ Low Stock"**
2. View all items below their threshold
3. Plan restocking based on report

#### Bill History

1. Click **"📜 Bill History"**
2. Search by bill number, customer name, or phone
3. Click **"View Details"** to see full bill
4. Click **"Print Again"** to reprint

#### Warranty Items (Bill Back)

1. Click **"↩️ Warranty-Items"**
2. Record returned items
3. Track warranty claims

---

## File Documentation

### Core Application Files

#### app.py

**Purpose**: Main application entry point

**Functions**:

- `LoginDialog`: Authentication dialog (username/password)
- `initialize_database()`: Creates database tables on first run
- Application setup: Theme, fonts, icons, window management
- Main window initialization and launch

**Key Features**:

- Windows taskbar icon fix
- Fusion theme with custom stylesheet
- Light color palette
- Login authentication (currently disabled for development)

#### exe.py

**Purpose**: Build script for creating standalone executable

**Functions**:

- `check_requirements()`: Verifies all dependencies installed
- `build_exe()`: Runs PyInstaller with proper configuration

**Build Process**:

1. Clean old builds
2. Run PyInstaller with --onedir mode
3. Include icons, database, windows folders
4. Add hidden imports for all libraries
5. Create bills folder in output
6. Verify files and report size

**Usage**: `python exe.py`

**Output**: `dist/7StarBatteryShop/7StarBatteryShop.exe`

### Database Files

#### database/db.py

**Purpose**: Database connection and session management

**Components**:

- `engine`: SQLAlchemy engine for battery_shop.db
- `SessionLocal`: Session factory for database operations
- `Base`: Declarative base for models

#### database/models.py

**Purpose**: SQLAlchemy ORM models

**Models**:

- `Product`: Battery product master data
- `Stock`: Inventory quantities and thresholds
- `Bill`: Customer bill headers
- `BillItem`: Bill line items

**Relationships**:

- Product ↔ Stock (One-to-Many)
- Product ↔ BillItems (One-to-Many)
- Bill ↔ BillItems (One-to-Many)

### Window/Dialog Files

#### windows/main_window.py

**Purpose**: Main POS window with stock management

**Classes**:

- `MainWindow`: Main application window
- `AddStockDialog`: Add new product dialog
- `UpdateStockDialog`: Update existing product dialog

**Key Methods**:

- `load_data()`: Load and filter stock table
- `load_brands()`: Populate brand filter dropdown
- `refresh_data()`: Clear filters and reload
- `add_stock()`: Open add stock dialog
- `update_stock()`: Open update stock dialog
- `delete_stock()`: Remove product with confirmation
- `create_new_bill()`: Launch bill creation dialog
- `show_*_report()`: Open various report dialogs
- `open_excel_import()`: Launch Excel import

**UI Features**:

- Gradient header with logos
- Summary cards (products, quantity, value)
- Real-time filtering (brand, type, placement)
- Search functionality
- Color-coded low stock items

#### windows/bill_dialog.py

**Purpose**: Create and manage customer bills

**Class**: `BillDialog`

**Key Features**:

- Dual-panel layout: Products (left) and Cart (right)
- Product selection with click or double-click
- Quantity validation against available stock
- Custom items support
- Discount application
- Payment method selection
- Real-time total calculation

**Cart Management**:

- Add products from inventory
- Add custom items (non-inventory)
- Remove items from cart
- Automatic subtotal and net amount calculation

**Validation**:

- Customer name and phone required
- Stock availability check
- Prevents duplicate products in cart
- Quantity cannot exceed available stock

#### windows/bill_preview.py

**Purpose**: Preview bill before printing (GUI display)

**Class**: `BillPreviewDialog`

**Features**:

- Logo display (left side)
- Shop name and tagline
- Professional text-formatted bill
- Save as PDF button
- Print button
- Close button

**Bill Format**:

- Header with logo and shop details
- Bill number and date
- Customer information
- Table with complete vertical borders
- Product details: Model, Brand/Type, Qty, Rate, Total
- Subtotal, Discount, Total
- Payment method
- Thank you footer

#### windows/bill_printer.py

**Purpose**: Generate PDF and text bills for printing

**Key Functions**:

- `format_receipt(bill, items)`: Format bill as text (60 char width)
- `print_bill(bill, items)`: Main print function
  - Saves TXT file (backup)
  - Generates PDF with logo
  - Attempts to print PDF
  - Opens PDF for viewing if no printer
- `save_bill_as_pdf(bill, items)`: Create professional PDF
  - A5 paper size (148mm x 210mm)
  - Logo on left, shop name in center
  - Colored headers (#1a237e - dark blue)
  - Professional table layout
  - Totals with green highlighting
- `print_bill_from_db(bill_id)`: Reprint existing bill

**PDF Generation**:

- Uses reportlab library
- Custom header table with logo
- Styled fonts and colors
- Grid tables with borders
- Professional formatting

**Fallback Behavior**:

- With printer: Sends to Windows print dialog
- Without printer: Opens PDF in default viewer
- Always saves both TXT and PDF files

#### windows/bill_history.py

**Purpose**: View and search past bills

**Class**: `BillHistoryDialog`

**Features**:

- Search by bill number, customer name, phone
- Date range display
- Bill details view
- Reprint functionality
- Summary statistics

#### windows/customer_khata_dialog.py

**Purpose**: Detailed view for a specific Khata customer

**Class**: `CustomerKhataDialog`

**Features**:

- **Stock Out (Bills) Tab**: List of all credit bills, status (Paid/Due), bulk printing, and bulk reporting.
- **Money History Tab**: Ledger view of bills vs payments, running balance calculation.
- **PDF Statement**: Generate account statement for date range.
- **Payment Entry**: Record new payments.

#### windows/permanent_customer_dialog.py

**Purpose**: Manage list of permanent customers (Khata users)

**Class**: `PermanentCustomerDialog`

**Features**:

- Add/Edit/Delete customers
- View "Total Shop Receivables" (Global Due Amount)
- Search customers
- Double-click to open `CustomerKhataDialog`

#### windows/khata_pdf_generator.py

**Purpose**: Generate PDF reports for Khata system

**Functions**:

- `generate_khata_statement`: Detailed ledger statement with logo.
- `generate_bill_summary_report`: Summary of selected bills with product details.

#### windows/stock_out_report.py

**Purpose**: Sales audit report with Excel export

**Class**: `StockOutReportDialog`

**Features**:

- Date range filtering (Today/Yesterday/Week/Month/Custom)
- Summary metrics display
- Detailed transaction table
- Excel export with logo and formatting
- Delete bill functionality

**Excel Export Structure**:

- Logo in cell A1
- Shop name (merged B1:J2)
- Subtitle and date range
- Summary section
- Header row with colored background
- Data rows with borders
- Adjusted column widths

#### windows/stock_in_report.py

**Purpose**: Current inventory report with Excel export

**Class**: `StockInReportDialog`

**Features**:

- Real-time inventory snapshot
- Summary metrics (products, quantity, value, low stock)
- Product details table
- Low stock highlighting (red text)
- Excel export

**Excel Export Structure**:

- Logo in cell A1
- Shop name and subtitle
- Summary metrics
- Header row (#17a2b8 - teal color)
- Data rows with stock values
- Low stock items in red

#### windows/low_stock_report.py

**Purpose**: Quick view of low stock items

**Class**: `LowStockReportDialog`

**Features**:

- Filtered view of items below threshold
- Color-coded alerts
- Quick access for restocking decisions

#### windows/bill_back.py

**Purpose**: Warranty returns management

**Class**: `BillBackDialog`

**Features**:

- Record returned items
- Track customer and bill details
- Manage warranty claims
- Return reason documentation

#### windows/excel_import_dialog.py

**Purpose**: Bulk import products from Excel

**Classes**:

- `ExcelParser`: Parse and validate Excel files
- `ProductMatcher`: Match against existing database
- `ExcelPreviewDialog`: Preview import with NEW/UPDATE status
- `ImportSummaryDialog`: Show import results
- `ExcelImportDialog`: Main import orchestrator

**Import Process**:

1. Browse for Excel file
2. Parse file and validate structure
3. Check for required columns
4. Validate data types and values
5. Match against existing products (model+brand+type+placement)
6. Show preview with color-coded status
7. Execute import on user confirmation
8. Display summary results

**Validation Rules**:

- Required columns: Model, Brand, Type, Placement
- Type must be: "New" or "Branded"
- Placement must be: "Internal" or "External"
- Quantity, Price: numeric >= 0
- Threshold: numeric > 0

**Matching Logic**:

- Case-insensitive on model and brand
- Exact match on type and placement
- UPDATE: Adds quantity, updates price
- NEW: Creates new product and stock

---

## Building Executable

### Using exe.py (Recommended)

The project includes an automated build script:

```bash
python exe.py
```

**What it does**:

1. Checks all dependencies
2. Cleans old build files
3. Runs PyInstaller with optimized settings
4. Creates bills folder
5. Verifies icons and executable
6. Reports build size and location

**Output**: `dist/7StarBatteryShop/`

**Contents**:

- `7StarBatteryShop.exe` - Main executable
- `icons/` - Logo and app icon
- `bills/` - Generated bills folder
- DLLs and dependencies

### Manual PyInstaller

If needed, you can build manually:

```bash
pip install pyinstaller
pyinstaller --name=7StarBatteryShop --onedir --windowed --icon=icons/7star.ico --add-data="icons;icons" --add-data="database;database" --add-data="windows;windows" app.py
```

### Running the Executable

1. Navigate to `dist/7StarBatteryShop/`
2. Double-click `7StarBatteryShop.exe`
3. Database will be created in the same folder

---

## Customization

### Shop Details (config.py)

All shop information is centralized in **`config.py`**. Update this single file to change shop details across all bills, PDFs, and Excel reports:

```python
# Shop Configuration
SHOP_NAME = "Your Shop Name"
SHOP_ADDRESS = "Your Shop Address"
SHOP_MOBILE = "Your Contact Numbers"

# Visual Settings
THEME_COLOR = "#1a237e"  # Dark Blue
SECONDARY_COLOR = "#17a2b8"  # Teal
```

**This affects:**

- Bill PDFs (header with shop name, address, mobile)
- Bill Preview window
- Excel report exports (Stock-In, Stock-Out, Day-Book, Low Stock)
- Khata PDF statements
- Main window title

### Logo

Replace the following files:

- **Logo for bills**: `icons/logo.png` (recommended: 200x200 pixels, PNG with transparency)
- **App icon**: `icons/7star.ico` (recommended: 256x256 pixels, ICO format)

### Colors

**Main theme color** (#1a237e - dark blue):

- Used in headers, buttons, highlights
- Change `THEME_COLOR` in `config.py`

**Secondary color** (#17a2b8 - teal):

- Used in reports and accents
- Change `SECONDARY_COLOR` in `config.py`

### Database Location

Default: `battery_shop.db` in application folder

To change, edit `database/db.py` line 3:

```python
DATABASE_URL = "sqlite:///your_database.db"
```

---

## Troubleshooting

### Common Issues

**Issue**: "reportlab not installed" error

- **Solution**: `pip install reportlab`

**Issue**: Excel import fails

- **Solution**: Check Excel file format (xlsx), verify required columns

**Issue**: PDF doesn't print

- **Solution**:
  - Check printer connection
  - PDF will open for viewing if no printer available
  - Files always saved in `bills/` folder

**Issue**: Low stock not highlighted

- **Solution**: Check low stock threshold in product settings

**Issue**: Build fails

- **Solution**:
  - Ensure all dependencies installed
  - Check Python version (3.10+)
  - Try: `pip install --upgrade pyinstaller`

### Database Issues

**Reset database**: Delete `battery_shop.db` file (will lose all data!)

**Backup database**: Copy `battery_shop.db` file to safe location

---

## Developer Notes

### Code Organization

- Clean separation of concerns (database, UI, business logic)
- Production-ready code (no debug statements)
- Comprehensive error handling
- Professional UI/UX design

### Key Design Decisions

1. **SQLite**: Chosen for simplicity and portability
2. **PySide6**: Modern Qt6 framework for native look
3. **Dual bill format**: TXT for backup, PDF for presentation
4. **Smart product matching**: Prevents duplicates while allowing variations
5. **Quantity addition**: Excel import adds to stock (not replaces)

### Future Enhancements

- Multi-user support with role-based access
- Barcode scanning for quick product selection
- SMS notifications for low stock
- Cloud backup integration
- Multi-currency support
- Advanced analytics and charts

---

## PostgreSQL Cloud Migration

For deploying this app across multiple shops with centralized data, see **[migrate_postgre.md](migrate_postgre.md)** which covers:

- Migrating from SQLite to PostgreSQL cloud database
- Multi-shop POS setup with centralized data
- Building an admin panel for analytics and visualization
- Hybrid offline/online mode with automatic sync

---

## License

Private software developed for **7 Star Battery Shop**.
All rights reserved.

---

## Credits

**Developed for**: 7 Star Battery Shop
**Technology**: Python, PySide6, SQLAlchemy, reportlab, openpyxl
**Version**: 2.3
**Last Updated**: February 2026

---

**For support or modifications, contact the development team.**
