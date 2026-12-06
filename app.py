import os
import re
import sys
import subprocess
import streamlit as st
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from barcode import get_barcode_class
from barcode.writer import ImageWriter
import qrcode
from PIL import Image, ImageTk

APP_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = APP_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

FORMATS = {
    "Code 128": "code128",
    "Code 39": "code39",
    "EAN-13": "ean13",
    "EAN-8": "ean8",
    "UPC-A": "upca",
    "ISBN-13": "isbn",
}
BG = "#101827"
PANEL = "#1b283b"
FIELD = "#25354d"
FG = "#edf2f7"
MUTED = "#aab8ca"
ACCENT = "#5b9cff"


def safe_filename(name):
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", str(name)).strip("_")
    return cleaned or "generated_code"


def validate_barcode(fmt, value):
    if not value:
        raise ValueError("Enter a barcode value.")
    if fmt in ("ean13", "ean8", "upca", "isbn"):
        if not value.isdigit():
            raise ValueError("This format accepts digits only.")
        lengths = {"ean13": (12, 13), "ean8": (7, 8), "upca": (11, 12), "isbn": (13,)}
        if len(value) not in lengths[fmt]:
            raise ValueError(f"Invalid number of digits for {fmt.upper()}.")
    if fmt == "code39" and not re.fullmatch(r"[0-9A-Z .$/+%-]+", value.upper()):
        raise ValueError("Code 39 supports A-Z, 0-9, space and - . $ / + %.")
    if fmt == "isbn" and not value.startswith(("978", "979")):
        raise ValueError("ISBN-13 normally starts with 978 or 979.")


def make_barcode(value, fmt_name, output_path):
    fmt = FORMATS[fmt_name]
    validate_barcode(fmt, value)
    cls = get_barcode_class(fmt)
    code = cls(value, writer=ImageWriter())
    return Path(code.save(str(Path(output_path).with_suffix("")), options={
        "module_width": 0.25, "module_height": 15.0, "quiet_zone": 6.5,
        "font_size": 10, "text_distance": 5, "write_text": True, "dpi": 300
    }))


def make_qr(value, output_path, box_size=10, border=4):
    if not value.strip():
        raise ValueError("Enter text or a URL for the QR code.")
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                       box_size=box_size, border=border)
    qr.add_data(value)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    path = Path(output_path).with_suffix(".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


class AdvancedBarcodeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Barcode & QR Studio")
        self.root.geometry("900x700")
        self.root.minsize(760, 620)
        self.root.configure(bg=BG)
        self.preview_image = None
        self.last_file = None
        self.setup_style()
        self.build_ui()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=FG)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED)
        style.configure("Title.TLabel", background=BG, foreground=FG,
                        font=("Segoe UI", 23, "bold"))
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL, foreground=FG, padding=(18, 10))
        style.map("TNotebook.Tab", background=[("selected", ACCENT)])
        style.configure("TButton", background=ACCENT, foreground="white",
                        padding=9, borderwidth=0, font=("Segoe UI", 10, "bold"))
        style.map("TButton", background=[("active", "#397bd8")])
        style.configure("TEntry", fieldbackground=FIELD, foreground=FG,
                        insertcolor=FG, padding=8)
        style.configure("TCombobox", fieldbackground=FIELD, foreground=FG, padding=7)
        style.configure("TLabelFrame", background=PANEL, foreground=FG)
        style.configure("TLabelFrame.Label", background=PANEL, foreground=FG)

    def build_ui(self):
        shell = ttk.Frame(self.root, padding=22)
        shell.pack(fill="both", expand=True)
        ttk.Label(shell, text="Advanced Barcode & QR Studio", style="Title.TLabel").pack(anchor="w")
        ttk.Label(shell, text="Generate • Create QR codes • Bulk export • Scan • Print",
                  style="Muted.TLabel").pack(anchor="w", pady=(3, 16))

        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)
        self.barcode_tab = ttk.Frame(self.tabs, padding=18)
        self.qr_tab = ttk.Frame(self.tabs, padding=18)
        self.bulk_tab = ttk.Frame(self.tabs, padding=18)
        self.scan_tab = ttk.Frame(self.tabs, padding=18)
        self.tabs.add(self.barcode_tab, text="Barcode")
        self.tabs.add(self.qr_tab, text="QR Code")
        self.tabs.add(self.bulk_tab, text="Bulk Excel")
        self.tabs.add(self.scan_tab, text="Webcam Scanner")
        self.build_barcode_tab()
        self.build_qr_tab()
        self.build_bulk_tab()
        self.build_scan_tab()

        footer = ttk.Frame(shell)
        footer.pack(fill="x", pady=(12, 0))
        self.status = tk.StringVar(value="Ready")
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        ttk.Button(footer, text="Open Output Folder", command=self.open_output).pack(side="right")

    def field(self, parent, label, variable, row, values=None):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=9)
        if values:
            widget = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly")
        else:
            widget = ttk.Entry(parent, textvariable=variable)
        widget.grid(row=row, column=1, sticky="ew", padx=(16, 0), pady=9)
        parent.columnconfigure(1, weight=1)
        return widget

    def build_barcode_tab(self):
        tab = self.barcode_tab
        self.bc_format = tk.StringVar(value="Code 128")
        self.bc_value = tk.StringVar()
        self.bc_name = tk.StringVar(value="my_barcode")
        self.field(tab, "Barcode format", self.bc_format, 0, list(FORMATS))
        self.field(tab, "Barcode value", self.bc_value, 1)
        self.field(tab, "File name", self.bc_name, 2)
        ttk.Label(tab, text="For retail formats, use valid numbers assigned to your product.",
                  style="Muted.TLabel").grid(row=3, column=0, columnspan=2, sticky="w", pady=8)
        actions = ttk.Frame(tab)
        actions.grid(row=4, column=0, columnspan=2, sticky="w", pady=15)
        ttk.Button(actions, text="Generate Barcode", command=self.generate_barcode).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Print Last Image", command=self.print_last).pack(side="left")
        self.preview = self.make_preview(tab)
        self.preview.grid(row=5, column=0, columnspan=2, sticky="nsew", pady=10)
        tab.rowconfigure(5, weight=1)

    def build_qr_tab(self):
        tab = self.qr_tab
        self.qr_value = tk.StringVar()
        self.qr_name = tk.StringVar(value="my_qr_code")
        self.field(tab, "Text or URL", self.qr_value, 0)
        self.field(tab, "File name", self.qr_name, 1)
        actions = ttk.Frame(tab)
        actions.grid(row=2, column=0, columnspan=2, sticky="w", pady=15)
        ttk.Button(actions, text="Generate QR Code", command=self.generate_qr).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Print Last Image", command=self.print_last).pack(side="left")
        self.qr_preview = self.make_preview(tab)
        self.qr_preview.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=10)
        tab.rowconfigure(3, weight=1)

    def make_preview(self, parent):
        frame = tk.Frame(parent, bg="white", bd=0, highlightthickness=1, highlightbackground="#41536d")
        label = tk.Label(frame, text="Generated image preview appears here",
                         bg="white", fg="#526174", font=("Segoe UI", 11))
        label.pack(fill="both", expand=True, padx=10, pady=10)
        frame.preview_label = label
        return frame

    def show_preview(self, path, widget=None):
        widget = widget or self.preview
        img = Image.open(path).convert("RGB")
        img.thumbnail((650, 230))
        photo = ImageTk.PhotoImage(img)
        widget.preview_label.configure(image=photo, text="")
        widget.preview_label.image = photo
        self.last_file = Path(path)
        self.status.set(f"Saved: {path}")

    def generate_barcode(self):
        try:
            name = safe_filename(self.bc_name.get())
            path = make_barcode(self.bc_value.get().strip(), self.bc_format.get(), OUTPUT_DIR / name)
            self.show_preview(path, self.preview)
            messagebox.showinfo("Success", f"Barcode saved:\n{path}")
        except Exception as e:
            messagebox.showerror("Barcode error", str(e))

    def generate_qr(self):
        try:
            path = make_qr(self.qr_value.get(), OUTPUT_DIR / safe_filename(self.qr_name.get()))
            self.show_preview(path, self.qr_preview)
            messagebox.showinfo("Success", f"QR code saved:\n{path}")
        except Exception as e:
            messagebox.showerror("QR error", str(e))

    def build_bulk_tab(self):
        tab = self.bulk_tab
        ttk.Label(tab, text="Generate many barcodes from an Excel spreadsheet.",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Label(tab, text="Excel columns: value | format | filename",
                  style="Muted.TLabel").pack(anchor="w", pady=5)
        ttk.Button(tab, text="Download Excel Template", command=self.template).pack(anchor="w", pady=8)
        ttk.Button(tab, text="Select Excel File & Generate All", command=self.bulk_generate).pack(anchor="w", pady=8)
        self.bulk_log = tk.Text(tab, height=16, bg=FIELD, fg=FG, insertbackground=FG,
                                relief="flat", wrap="word")
        self.bulk_log.pack(fill="both", expand=True, pady=(12, 0))
        self.bulk_log.insert("end", "Bulk generation results will appear here.\n")
        self.bulk_log.configure(state="disabled")

    def template(self):
        try:
            from openpyxl import Workbook
            path = filedialog.asksaveasfilename(defaultextension=".xlsx",
                initialfile="barcode_template.xlsx", filetypes=[("Excel workbook", "*.xlsx")])
            if not path:
                return
            wb = Workbook()
            ws = wb.active
            ws.title = "Barcodes"
            ws.append(["value", "format", "filename"])
            ws.append(["REVANTH123", "Code 128", "sample_code128"])
            ws.append(["123456789012", "EAN-13", "sample_ean13"])
            wb.save(path)
            self.status.set(f"Template saved: {path}")
        except Exception as e:
            messagebox.showerror("Template error", str(e))

    def bulk_generate(self):
        try:
            from openpyxl import load_workbook
            path = filedialog.askopenfilename(filetypes=[("Excel workbook", "*.xlsx")])
            if not path:
                return
            ws = load_workbook(path, data_only=True).active
            headers = [str(c.value).strip().lower() if c.value is not None else "" for c in ws[1]]
            required = ["value", "format", "filename"]
            if not all(h in headers for h in required):
                raise ValueError("Excel must contain headers: value, format, filename")
            indexes = [headers.index(h) for h in required]
            success, errors = 0, []
            for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                value, fmt, filename = [row[i] if i < len(row) else None for i in indexes]
                if value is None:
                    continue
                try:
                    fmt = str(fmt or "Code 128")
                    if fmt not in FORMATS:
                        raise ValueError(f"Unknown format: {fmt}")
                    out = make_barcode(str(value).strip(), fmt, OUTPUT_DIR / safe_filename(filename or f"barcode_{row_num}"))
                    success += 1
                except Exception as e:
                    errors.append(f"Row {row_num}: {e}")
            lines = [f"Completed: {success} barcode(s) generated."]
            lines += errors
            self.bulk_log.configure(state="normal")
            self.bulk_log.delete("1.0", "end")
            self.bulk_log.insert("end", "\n".join(lines))
            self.bulk_log.configure(state="disabled")
            self.status.set(f"Bulk export finished: {success} generated")
            messagebox.showinfo("Bulk generation", "\n".join(lines[:8]))
        except Exception as e:
            messagebox.showerror("Bulk generation error", str(e))

    def build_scan_tab(self):
        tab = self.scan_tab
        ttk.Label(tab, text="Use your webcam to read QR codes and supported barcodes.",
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Button(tab, text="Start Webcam Scanner", command=self.start_scanner).pack(anchor="w", pady=6)
        ttk.Button(tab, text="Stop Scanner", command=self.stop_scanner).pack(anchor="w", pady=6)
        self.scan_result = tk.StringVar(value="Scanner is stopped.")
        ttk.Label(tab, textvariable=self.scan_result, wraplength=700).pack(anchor="w", pady=15)
        ttk.Label(tab, text="Scanner requires a working camera. Press Q in the camera window to close it.",
                  style="Muted.TLabel").pack(anchor="w", pady=6)
        self.camera = None
        self.scanner_running = False

    def start_scanner(self):
        try:
            import cv2
            import zxingcpp
            if self.scanner_running:
                return
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                raise RuntimeError("Could not access webcam. Check camera permissions and connection.")
            self.scanner_running = True
            self.scan_result.set("Scanner running... point the camera at a code; press Q to stop.")
            while self.scanner_running:
                ok, frame = self.camera.read()
                if not ok:
                    break
                try:
                    results = zxingcpp.read_barcodes(frame)
                    for result in results:
                        text = result.text
                        self.scan_result.set(f"Detected: {text}  |  Format: {result.format}")
                        cv2.putText(frame, text[:60], (20, 35), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.7, (0, 200, 0), 2)
                except Exception:
                    pass
                cv2.imshow("Barcode / QR Scanner - press Q to close", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            self.stop_scanner()
        except ImportError:
            messagebox.showerror("Scanner packages missing",
                "Install the packages with:\npython -m pip install -r requirements.txt")
        except Exception as e:
            self.stop_scanner()
            messagebox.showerror("Scanner error", str(e))

    def stop_scanner(self):
        self.scanner_running = False
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        try:
            import cv2
            cv2.destroyAllWindows()
        except Exception:
            pass

    def print_last(self):
        if not self.last_file or not self.last_file.exists():
            messagebox.showwarning("Nothing to print", "Generate a barcode or QR code first.")
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(self.last_file), "print")
                self.status.set("Print command sent to the default image application.")
            elif sys.platform == "darwin":
                subprocess.Popen(["lp", str(self.last_file)])
                self.status.set("Print command sent.")
            else:
                subprocess.Popen(["lp", str(self.last_file)])
                self.status.set("Print command sent.")
        except Exception as e:
            messagebox.showerror("Print error", f"Could not send image to printer:\n{e}\n\nYou can open the PNG and print it manually.")

    def open_output(self):
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(OUTPUT_DIR))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(OUTPUT_DIR)])
            else:
                subprocess.Popen(["xdg-open", str(OUTPUT_DIR)])
        except Exception as e:
            messagebox.showerror("Folder error", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = AdvancedBarcodeApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.stop_scanner(), root.destroy()))
    root.mainloop()
