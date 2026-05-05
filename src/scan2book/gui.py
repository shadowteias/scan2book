from __future__ import annotations

import queue
import threading
from pathlib import Path

from .app import AppSettings, ProgressEvent, run_jobs, validate_settings

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ModuleNotFoundError:
    tk = None
    filedialog = None
    messagebox = None
    ttk = None


if tk is not None:

    class Scan2BookGui(tk.Tk):
        def __init__(self) -> None:
            super().__init__()
            self.title("scan2book GUI")
            self.geometry("900x760")
            self.minsize(820, 680)

            self.event_queue: queue.Queue[tuple[str, object]] = queue.Queue()
            self.worker: threading.Thread | None = None

            self.mode_var = tk.StringVar(value="folder")
            self.input_var = tk.StringVar()
            self.output_var = tk.StringVar()
            self.suffix_var = tk.StringVar(value="_2book")
            self.dpi_var = tk.IntVar(value=300)
            self.page_size_var = tk.StringVar(value="crop")
            self.crop_pad_left_var = tk.IntVar(value=24)
            self.crop_pad_top_var = tk.IntVar(value=24)
            self.crop_pad_right_var = tk.IntVar(value=24)
            self.crop_pad_bottom_var = tk.IntVar(value=24)
            self.max_skew_var = tk.DoubleVar(value=10.0)
            self.skip_blank_var = tk.BooleanVar(value=False)
            self.verbose_var = tk.BooleanVar(value=False)
            self.status_var = tk.StringVar(value="Ready")

            self._build_ui()
            self._refresh_mode()
            self.after(100, self._poll_events)

        def _build_ui(self) -> None:
            root = ttk.Frame(self, padding=12)
            root.pack(fill=tk.BOTH, expand=True)
            root.columnconfigure(1, weight=1)
            root.rowconfigure(7, weight=1)

            mode_frame = ttk.LabelFrame(root, text="Mode", padding=10)
            mode_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 10))
            ttk.Radiobutton(mode_frame, text="Single PDF", value="file", variable=self.mode_var, command=self._refresh_mode).pack(side=tk.LEFT, padx=(0, 10))
            ttk.Radiobutton(mode_frame, text="Folder batch", value="folder", variable=self.mode_var, command=self._refresh_mode).pack(side=tk.LEFT)

            ttk.Label(root, text="Input").grid(row=1, column=0, sticky="w", pady=4)
            ttk.Entry(root, textvariable=self.input_var).grid(row=1, column=1, sticky="ew", pady=4, padx=(8, 8))
            self.input_button = ttk.Button(root, text="Browse...", command=self._browse_input)
            self.input_button.grid(row=1, column=2, sticky="ew", pady=4)

            ttk.Label(root, text="Output").grid(row=2, column=0, sticky="w", pady=4)
            ttk.Entry(root, textvariable=self.output_var).grid(row=2, column=1, sticky="ew", pady=4, padx=(8, 8))
            self.output_button = ttk.Button(root, text="Browse...", command=self._browse_output)
            self.output_button.grid(row=2, column=2, sticky="ew", pady=4)

            options = ttk.LabelFrame(root, text="Options", padding=10)
            options.grid(row=3, column=0, columnspan=3, sticky="nsew", pady=(10, 10))
            for index in range(4):
                options.columnconfigure(index, weight=1)

            ttk.Label(options, text="Suffix").grid(row=0, column=0, sticky="w", pady=4)
            self.suffix_entry = ttk.Entry(options, textvariable=self.suffix_var)
            self.suffix_entry.grid(row=0, column=1, sticky="ew", pady=4, padx=(6, 10))
            ttk.Label(options, text="DPI").grid(row=0, column=2, sticky="w", pady=4)
            ttk.Spinbox(options, from_=72, to=1200, textvariable=self.dpi_var, increment=10).grid(row=0, column=3, sticky="ew", pady=4, padx=(6, 0))

            ttk.Label(options, text="Page size").grid(row=1, column=0, sticky="w", pady=4)
            ttk.Combobox(options, textvariable=self.page_size_var, values=("crop", "tight", "keep", "median", "max"), state="readonly").grid(row=1, column=1, sticky="ew", pady=4, padx=(6, 10))
            ttk.Label(options, text="Max skew").grid(row=1, column=2, sticky="w", pady=4)
            ttk.Spinbox(options, from_=0.0, to=30.0, textvariable=self.max_skew_var, increment=0.1).grid(row=1, column=3, sticky="ew", pady=4, padx=(6, 0))

            ttk.Label(options, text="Crop pad left").grid(row=2, column=0, sticky="w", pady=4)
            ttk.Spinbox(options, from_=0, to=500, textvariable=self.crop_pad_left_var).grid(row=2, column=1, sticky="ew", pady=4, padx=(6, 10))
            ttk.Label(options, text="Crop pad top").grid(row=2, column=2, sticky="w", pady=4)
            ttk.Spinbox(options, from_=0, to=500, textvariable=self.crop_pad_top_var).grid(row=2, column=3, sticky="ew", pady=4, padx=(6, 0))

            ttk.Label(options, text="Crop pad right").grid(row=3, column=0, sticky="w", pady=4)
            ttk.Spinbox(options, from_=0, to=500, textvariable=self.crop_pad_right_var).grid(row=3, column=1, sticky="ew", pady=4, padx=(6, 10))
            ttk.Label(options, text="Crop pad bottom").grid(row=3, column=2, sticky="w", pady=4)
            ttk.Spinbox(options, from_=0, to=500, textvariable=self.crop_pad_bottom_var).grid(row=3, column=3, sticky="ew", pady=4, padx=(6, 0))

            ttk.Checkbutton(options, text="Skip blank pages", variable=self.skip_blank_var).grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 2))
            ttk.Checkbutton(options, text="Verbose log", variable=self.verbose_var).grid(row=4, column=2, columnspan=2, sticky="w", pady=(8, 2))

            actions = ttk.Frame(root)
            actions.grid(row=4, column=0, columnspan=3, sticky="ew")
            actions.columnconfigure(0, weight=1)
            self.convert_button = ttk.Button(actions, text="Convert", command=self._start_conversion)
            self.convert_button.grid(row=0, column=0, sticky="e", pady=(0, 10))

            self.progress = ttk.Progressbar(root, mode="determinate", maximum=100)
            self.progress.grid(row=5, column=0, columnspan=3, sticky="ew")

            ttk.Label(root, textvariable=self.status_var).grid(row=6, column=0, columnspan=3, sticky="w", pady=(8, 6))

            log_frame = ttk.LabelFrame(root, text="Log", padding=8)
            log_frame.grid(row=7, column=0, columnspan=3, sticky="nsew")
            log_frame.rowconfigure(0, weight=1)
            log_frame.columnconfigure(0, weight=1)

            self.log_text = tk.Text(log_frame, wrap="word", height=18, state="disabled")
            self.log_text.grid(row=0, column=0, sticky="nsew")
            scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
            scrollbar.grid(row=0, column=1, sticky="ns")
            self.log_text.configure(yscrollcommand=scrollbar.set)

        def _refresh_mode(self) -> None:
            is_folder = self.mode_var.get() == "folder"
            self.suffix_entry.configure(state="normal" if is_folder else "disabled")

        def _browse_input(self) -> None:
            if self.mode_var.get() == "folder":
                selected = filedialog.askdirectory(title="Select input folder")
            else:
                selected = filedialog.askopenfilename(title="Select input PDF", filetypes=[("PDF files", "*.pdf *.PDF"), ("All files", "*")])
            if selected:
                self.input_var.set(selected)

        def _browse_output(self) -> None:
            if self.mode_var.get() == "folder":
                selected = filedialog.askdirectory(title="Select output folder")
            else:
                selected = filedialog.asksaveasfilename(title="Select output PDF", defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
            if selected:
                self.output_var.set(selected)

        def _log(self, message: str) -> None:
            self.log_text.configure(state="normal")
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state="disabled")

        def _set_controls_enabled(self, enabled: bool) -> None:
            state = "normal" if enabled else "disabled"
            self.convert_button.configure(state=state)
            self.input_button.configure(state=state)
            self.output_button.configure(state=state)

        def _build_settings(self) -> AppSettings:
            common_kwargs = dict(
                suffix=self.suffix_var.get(),
                dpi=self.dpi_var.get(),
                page_size=self.page_size_var.get(),
                crop_pad_left=self.crop_pad_left_var.get(),
                crop_pad_top=self.crop_pad_top_var.get(),
                crop_pad_right=self.crop_pad_right_var.get(),
                crop_pad_bottom=self.crop_pad_bottom_var.get(),
                max_skew=self.max_skew_var.get(),
                skip_blank_pages=self.skip_blank_var.get(),
                verbose=self.verbose_var.get(),
            )
            if self.mode_var.get() == "folder":
                return AppSettings(input_dir=Path(self.input_var.get()), output_dir=Path(self.output_var.get()), **common_kwargs)
            return AppSettings(input_pdf=Path(self.input_var.get()), output_pdf=Path(self.output_var.get()), **common_kwargs)

        def _start_conversion(self) -> None:
            try:
                settings = self._build_settings()
                validate_settings(settings)
            except Exception as error:  # noqa: BLE001
                messagebox.showerror("Invalid settings", str(error), parent=self)
                return

            self.progress.configure(value=0)
            self.status_var.set("Starting conversion...")
            self._log("Starting conversion")
            self._set_controls_enabled(False)

            def worker() -> None:
                try:
                    summary = run_jobs(settings, progress_callback=lambda event: self.event_queue.put(("progress", event)))
                    self.event_queue.put(("done", summary))
                except Exception as error:  # noqa: BLE001
                    self.event_queue.put(("error", error))

            self.worker = threading.Thread(target=worker, daemon=True)
            self.worker.start()

        def _handle_progress(self, event: ProgressEvent) -> None:
            if event.kind == "job_started":
                self.status_var.set(event.message)
                self._log(event.message)
                if event.job_count > 0:
                    self.progress.configure(value=((event.job_index - 1) / event.job_count) * 100)
                return

            if event.kind == "page" and event.total_pages > 0:
                completed_jobs = max(0, event.job_index - 1)
                job_fraction = event.current_page / event.total_pages
                total_fraction = (completed_jobs + job_fraction) / max(event.job_count, 1)
                self.progress.configure(value=total_fraction * 100)
                self.status_var.set(event.message or f"Processing page {event.current_page}/{event.total_pages}")
                return

            if event.kind in {"job_finished", "job_failed", "batch_finished"}:
                self.status_var.set(event.message)
                self._log(event.message)
                if event.kind == "job_finished" and event.job_count > 0:
                    self.progress.configure(value=(event.job_index / event.job_count) * 100)
                if event.kind == "batch_finished":
                    self.progress.configure(value=100)
                return

            if event.message:
                self.status_var.set(event.message)

        def _poll_events(self) -> None:
            try:
                while True:
                    kind, payload = self.event_queue.get_nowait()
                    if kind == "progress":
                        self._handle_progress(payload)
                    elif kind == "done":
                        summary = payload
                        self._set_controls_enabled(True)
                        self.status_var.set(f"Completed {summary.completed_jobs}/{summary.total_jobs} job(s)")
                        if summary.failed_jobs:
                            messagebox.showwarning(
                                "Completed with errors",
                                f"Completed {summary.completed_jobs}/{summary.total_jobs} job(s).\nFailed: {summary.failed_jobs}",
                                parent=self,
                            )
                        else:
                            messagebox.showinfo("Completed", f"Completed {summary.completed_jobs} job(s)", parent=self)
                    elif kind == "error":
                        self._set_controls_enabled(True)
                        messagebox.showerror("Conversion failed", str(payload), parent=self)
                        self.status_var.set("Failed")
                        self._log(f"Failed: {payload}")
            except queue.Empty:
                pass
            self.after(100, self._poll_events)

else:

    class Scan2BookGui:
        def __init__(self) -> None:
            raise RuntimeError(
                "Tkinter is not available in this Python environment. "
                "Install the Python Tk package or run the packaged Windows build instead."
            )


def main() -> None:
    app = Scan2BookGui()
    if hasattr(app, "mainloop"):
        app.mainloop()


if __name__ == "__main__":
    main()
