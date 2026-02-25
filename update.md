# Updates Log

1. **Fixed Duplicate Item Entry in Bill**
   - Modified the "New Bill" cart logic.
   - When adding a product that is already in the cart, the quantity is now increased instead of creating a new row.
   - The total price for the item is automatically recalculated.

2. **View Invoice Feature with Item Date Tracking** (Feb 11, 2026)
   - Added `created_date` field to `KhataBillItem` model to track when each item was added to an invoice
   - Added database migration to add `created_date` column to existing `khata_bill_items` table
   - Updated `bill_dialog.py` to set `created_date=datetime.now()` when adding items to invoices
   - Added "👁️ View Invoice" button (cyan) in Khata customer dialog
   - Created `ViewInvoiceDialog` class showing items with Date Added column
   - Items sorted chronologically (oldest to newest) for easy tracking

3. **Date Column in PDFs and Printed Bills** (Feb 11, 2026)
   - Updated multi-bill PDF report (`khata_pdf_generator.py`) to show `[DD-MM]` date prefix for each item
   - Updated single bill print (`bill_printer.py`) with new "Date" column showing `DD-MM` format
   - Now you can easily see which product was bought on which day in all reports

4. **Simplified Khata Bill PDF - No Full History** (Feb 11, 2026)
   - Added "Simple Slip" button in Khata customer dialog (purple button)
   - New `generate_simple_khata_statement()` function creates SHORT PDF with only:
     - TOTAL BILL: Rs. X
     - TOTAL PAID: Rs. Y
     - PENDING AMOUNT: Rs. Z (highlighted)
   - Ideal for long-term customers - keeps PDF short (no years of transaction history)
   - Removed detailed "Previous Pending Dues" table from printed khata bills
   - Now shows pending invoice numbers inline: `Previous Pending INV(1, 2, 3): Rs. 5,000`
   - Removed "STATUS: DUE" line from end of khata bills for cleaner output

5. **Production Ready** (Feb 11, 2026)
   - All Python files compile without errors
   - All module imports verified
   - Database structure validated (9 tables)
   - Ready for multi-shop deployment

6. **Day Book Payment Filter** (Feb 12, 2026)
   - Added payment method filter dropdown: All, Cash, Card, Online, Khata
   - Summary shows filtered totals with payment type label
   - Removed "Net Sales" from summary (only shows Total Sales)
   - Excel export includes payment filter info

7. **Bill Back Enhancement** (Feb 12, 2026)
   - Bill Back now ONLY restocks items to inventory
   - No longer creates Warranty Items record (cleaner workflow)
   - Items removed from bill history and day book automatically
   - Works for both regular bills and Khata bills

8. **Warranty PDF Improvements** (Feb 12, 2026)
   - Header now matches standard bill format (Logo + Shop Name + Title)
   - All columns have text wrapping (no overlapping phone numbers)
   - Date column moved to the end of table
   - Professional consistent look across all reports

9. **User Name in Bills** (Feb 12, 2026)
   - Added `user_name` field to Bill model
   - New "User:" input field in bill dialog (defaults to "Admin")
   - User name displayed on printed invoice (instead of hardcoded "ADMIN")
   - Database migration auto-adds column to existing bills

10. **Khata Bills Search & Filter** (Feb 12, 2026)
    - Added search box to search bills by bill number
    - Added status filter dropdown: All, Due, Partial, Paid
    - All filters work together (date + search + status)
    - Clear button resets all filters

11. **Daily Expenses Tracker** (Feb 25, 2026)
    - New "💰 Expenses" button on homepage
    - Full expense management: Add, Update (double-click), Delete expenses
    - Each expense has Date, Description, and Amount
    - Search expenses by date range and description
    - Generate professional PDF expense report (A5 format)
    - Summary shows total expenses and count

12. **Product Update History** (Feb 25, 2026)
    - New `ProductHistory` model tracks all product add/update actions
    - History logged automatically when adding new stock or updating existing products
    - Tracks: model, brand, type, placement, price, and quantity changes
    - Stock-In Report now has 📋 History column — click to view product change log
    - Excel export includes "Product History" as a second sheet

13. **Searchable Khata Customer Dropdown** (Feb 25, 2026)
    - Khata customer dropdown in "New Bill" dialog is now searchable
    - Type customer name to filter/search with autocomplete
    - Case-insensitive matching with partial name support (MatchContains)

14. **Real-time Search on Homepage** (Feb 25, 2026)
    - Search bar now filters products instantly as you type
    - No need to click a search button — removed search button
    - Searches across model, brand, type, placement, and location
