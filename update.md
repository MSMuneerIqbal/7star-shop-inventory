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
