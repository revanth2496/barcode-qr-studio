# Advanced Barcode & QR Studio

A Python desktop application for VS Code with barcode generation, QR code creation, bulk Excel generation, webcam scanning, image printing, and a dark interface.

## Features
- Generate Code 128, Code 39, EAN-13, EAN-8, UPC-A, and ISBN-13 barcodes
- Generate QR codes from text or URLs
- Preview generated images
- Bulk barcode creation from `.xlsx` spreadsheets
- Download an Excel template from the app
- Scan QR codes and supported barcodes using a webcam
- Send generated PNG images to the default printer
- Dark-themed Tkinter interface

## Setup (Windows / VS Code)

1. Extract the ZIP and open the `Barcode_Generator_Advanced` folder in VS Code.
2. Open **Terminal → New Terminal**.
3. Make sure the terminal is in the folder containing `app.py` and `requirements.txt`. Run `dir` to check.
4. Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

6. Run:

```powershell
python app.py
```

## Bulk Excel format

Use the **Bulk Excel** tab to download a template. Keep these exact column headers:

| value | format | filename |
|---|---|---|
| REVANTH123 | Code 128 | sample_code128 |
| 123456789012 | EAN-13 | sample_ean13 |

Supported format names must match the app's labels: `Code 128`, `Code 39`, `EAN-13`, `EAN-8`, `UPC-A`, `ISBN-13`.

Generated files are saved in the `output` folder.

## Webcam scanner
Click **Start Webcam Scanner**. The app opens a camera window; point it at a code. Press **Q** in the camera window or click Stop Scanner to stop. Camera access must be allowed by Windows. Some integrated webcams may need another application closed first.

## Printing
Generate an image, then click **Print Last Image**. This sends the PNG to the system's default image-printing application/printer. Printer selection and paper layout are handled by Windows; if no print command is available, open the PNG from `output` and print it manually.

## Notes
- Webcam scanning uses OpenCV and ZXing-C++; if installation fails on your Python version, use a supported 64-bit Python version (Python 3.11 or 3.12 is a practical choice).
- For retail sale, use valid product identifiers assigned by the appropriate numbering authority. Generating a barcode graphic does not assign a registered product number.
