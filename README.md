# Excel Converter

Excel Converter turns a customer payment spreadsheet into an Excel file of ready-to-send payment reminder SMS messages. It provides a browser interface for selecting or dragging in a spreadsheet, previewing the first five messages, and downloading the complete result.

## Features

- Accepts `.xlsx`, `.xls`, and `.csv` input files.
- Matches required columns without regard to capitalization, spaces, periods, underscores, or hyphens.
- Converts Kenyan `+254` and `254` phone prefixes to a leading `0` and removes common phone-number separators.
- Skips rows without a phone number.
- Exports an `.xlsx` file with `Mobile Number` and `Message` columns.
- Limits uploaded files to 16 MB.

## Required spreadsheet columns

Each input file must include:

| Column | Example |
| --- | --- |
| First Name | Amina |
| Due Payment Date | 2026-12-31 |
| Minimum Payment Due | 2500 |
| Mobile Number | +254712345678 |

Column names may use different capitalization or separators. The mobile number column may also be named `Mobile No`.

## Run locally

Use Python 3.12 or later. From the project directory, create and activate a virtual environment, install the requirements, and start the Flask app:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Then open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Use the converter

1. Select or drag a spreadsheet into the upload area.
2. Choose **Convert & Preview** to check the first five generated messages.
3. Choose **Download SMS Output (.xlsx)** to download the full conversion.

The generated message includes the customer name, minimum amount due, due date, Paybill 200999 instructions, and a note to ignore the reminder if payment has already been made.
