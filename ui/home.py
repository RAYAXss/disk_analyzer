import customtkinter as ctk
from tkinter import filedialog, ttk
from core.directories import DirectoryManager
import threading
import time


class Home(ctk.CTk):

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title("Disk Analyzer")
        self.center_window(1500, 900)
        self.configure(fg_color="#0F1117")

        self.directory_manager = None

        # Mapping node_id -> tree item id (pour updates de taille)
        self._node_map: dict[str, str] = {}

        # Compteur pour throttler les updates UI (évite de spammer after())
        self._pending_ui: list = []
        self._ui_flush_scheduled = False

        # Statistiques du scan en cours / terminé
        self._file_count = 0
        self._dir_count = 0
        self._total_bytes = 0
        self._scan_started_at = 0.0
        self._scan_cancelled = False

        self.create_menu()
        self.create_main_frame()

    def center_window(self, width: int, height: int) -> None:
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{width}x{height}+{(sw-width)//2}+{(sh-height)//2}")

    # ==================================================
    # MENU
    # ==================================================

    def create_menu(self):
        self.menu_bar = ctk.CTkFrame(self, fg_color="#151821", corner_radius=0, height=58)
        self.menu_bar.pack(fill="x")
        self.menu_bar.pack_propagate(False)

        self.title_label = ctk.CTkLabel(
            self.menu_bar,
            text="💽  Disk Analyzer",
            font=("Segoe UI Semibold", 16),
            text_color="#E6EAF2",
        )
        self.title_label.pack(side="left", padx=(18, 25))

        self.new_directory_button = ctk.CTkButton(
            self.menu_bar,
            text="📂  Nouveau dossier",
            command=self.select_directory,
            font=("Segoe UI", 12),
            height=36,
            corner_radius=8,
        )
        self.new_directory_button.pack(side="left", padx=5, pady=10)

        self.cancel_button = ctk.CTkButton(
            self.menu_bar,
            text="✕  Annuler",
            command=self.cancel_scan,
            font=("Segoe UI", 12),
            height=36,
            corner_radius=8,
            fg_color="#3A2230",
            hover_color="#4A2838",
            text_color="#FF8FA3",
        )

        # Résumé compact : taille totale / fichiers / dossiers
        self.stats_label = ctk.CTkLabel(
            self.menu_bar,
            text="",
            font=("Segoe UI", 12),
            text_color="#8A90A0",
        )
        self.stats_label.pack(side="right", padx=18)

    # ==================================================
    # MAIN FRAME
    # ==================================================

    def create_main_frame(self):
        self.main_frame = ctk.CTkFrame(self, fg_color="#151821", corner_radius=12)
        self.main_frame.pack(fill="both", expand=True, padx=15, pady=15)

        self.tree_frame = ctk.CTkFrame(self.main_frame, fg_color="#151821")
        self.tree_frame.pack(fill="both", expand=True, padx=10, pady=(10, 4))

        # --- Zone de progression ---
        self.progress_container = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        # (pas pack pour l'instant)

        self.progress_label = ctk.CTkLabel(
            self.progress_container,
            text="",
            font=("Segoe UI Semibold", 13),
        )
        self.progress_label.pack(pady=(0, 4))

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_container, mode="determinate", width=500
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(0, 6))

        # Compteur d'éléments traités
        self.progress_detail = ctk.CTkLabel(
            self.progress_container,
            text="",
            font=("Segoe UI", 11),
            text_color="#8A90A0",
        )
        self.progress_detail.pack(pady=(0, 8))

        self.create_treeview()

    # ==================================================
    # TREEVIEW
    # ==================================================

    def create_treeview(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background="#1B1F2A",
            foreground="#E6EAF2",
            fieldbackground="#1B1F2A",
            borderwidth=0,
            rowheight=32,
            font=("Segoe UI", 11),
        )
        style.configure(
            "Treeview.Heading",
            background="#252A38",
            foreground="#FFFFFF",
            relief="flat",
            font=("Segoe UI Semibold", 11),
        )
        style.map(
            "Treeview",
            background=[("selected", "#3B82F6")],
            foreground=[("selected", "#FFFFFF")],
        )

        self.tree = ttk.Treeview(
            self.tree_frame, columns=("size", "type"), show="tree headings"
        )
        self.tree_scrollbar = ctk.CTkScrollbar(
            self.tree_frame, orientation="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=self.tree_scrollbar.set)

        self.tree.heading("#0", text="Nom")
        self.tree.heading("size", text="Taille")
        self.tree.heading("type", text="Type")
        self.tree.column("#0", width=620, anchor="w")
        self.tree.column("size", width=160, anchor="e")
        self.tree.column("type", width=120, anchor="center")

        self.tree.tag_configure("critical", foreground="#FF4D6D")
        self.tree.tag_configure("large", foreground="#FF9F43")
        self.tree.tag_configure("medium", foreground="#FFD166")
        self.tree.tag_configure("small", foreground="#7BD88F")
        self.tree.tag_configure("scanning", foreground="#5A6070")  # gris = en cours

        self.tree.pack(side="left", fill="both", expand=True)
        self.tree_scrollbar.pack(side="right", fill="y")

    # ==================================================
    # DIRECTORY SELECTION
    # ==================================================

    def select_directory(self):
        directory = filedialog.askdirectory()
        if not directory:
            return
        self.start_directory_scan(directory)

    def cancel_scan(self):
        if self.directory_manager is not None:
            self._scan_cancelled = True
            self.directory_manager.cancel()

    def start_directory_scan(self, directory: str):
        # Annule un scan précédent
        if self.directory_manager is not None:
            self.directory_manager.cancel()

        # Remet l'UI à zéro
        self.tree.delete(*self.tree.get_children())
        self._node_map.clear()
        self._pending_ui.clear()
        self._ui_flush_scheduled = False
        self._file_count = 0
        self._dir_count = 0
        self._total_bytes = 0
        self._scan_started_at = time.monotonic()
        self._scan_cancelled = False

        self.progress_bar.set(0)
        self.progress_label.configure(text="🔍  Analyse en cours... 0%")
        self.progress_detail.configure(text="")
        self.progress_container.pack(pady=(0, 6))
        self.stats_label.configure(text="")
        self.new_directory_button.configure(state="disabled")
        self.cancel_button.pack(side="left", padx=5, pady=10)

        thread = threading.Thread(
            target=self._scan_thread, args=(directory,), daemon=True
        )
        thread.start()

    def _scan_thread(self, directory: str):
        dm = DirectoryManager(
            directory,
            progress_callback=self._on_progress,
            node_callback=self._on_node,
        )
        self.directory_manager = dm
        dm.start()

        # Flush final puis termine
        self.after(0, self._finish_scan)

    # ==================================================
    # CALLBACKS (appelés depuis le thread de scan)
    # ==================================================

    def _on_progress(self, progress: float, processed: int, total: int):
        """Reçu du thread de scan — planifie une mise à jour UI."""
        self.after(0, self._update_progress_ui, progress, processed, total)

    def _on_node(self, node: dict, parent_id: str):
        """
        Reçu du thread de scan pour chaque fichier / dossier découvert.
        On accumule dans une liste et on flush par batch pour ne pas
        saturer la boucle Tk avec des milliers d'`after()`.
        """
        self._pending_ui.append((node, parent_id))
        if not self._ui_flush_scheduled:
            self._ui_flush_scheduled = True
            self.after(50, self._flush_pending_nodes)   # flush toutes les 50 ms

    # ==================================================
    # UI UPDATES (thread principal Tk uniquement)
    # ==================================================

    def _update_progress_ui(self, progress: float, processed: int, total: int):
        pct = progress * 100
        elapsed = max(time.monotonic() - self._scan_started_at, 1e-6)
        speed = processed / elapsed
        self.progress_bar.set(progress)
        self.progress_label.configure(text=f"🔍  Analyse en cours... {pct:.1f}%")
        self.progress_detail.configure(
            text=f"{processed:,} éléments traités sur ~{total:,}  •  {speed:,.0f} élém./s"
        )

    def _flush_pending_nodes(self):
        """Traite jusqu'à 200 nœuds en attente puis reschedule si besoin."""
        batch = self._pending_ui[:200]
        self._pending_ui = self._pending_ui[200:]

        for node, parent_id in batch:
            ntype = node.get("type")

            if ntype == "directory_update":
                # Met à jour la taille affichée du dossier
                node_id = node.get("_id", "")
                item_id = self._node_map.get(node_id)
                if item_id:
                    tag = self.get_size_tag(node["size"])
                    self.tree.item(
                        item_id,
                        values=(self.format_size(node["size"]), "Dossier"),
                        tags=(tag,),
                    )

            elif ntype == "directory":
                parent_item = self._node_map.get(parent_id, "")
                node_id = node.get("_id", "")
                item_id = self.tree.insert(
                    parent_item,
                    "end",
                    text=f"📁  {node['name']}",
                    values=("—", "Dossier"),
                    tags=("scanning",),
                    open=False,
                )
                self._node_map[node_id] = item_id
                self._dir_count += 1

            elif ntype == "file":
                p_id = node.get("_parent_id", "")
                parent_item = self._node_map.get(p_id, "")
                tag = self.get_size_tag(node["size"])
                self.tree.insert(
                    parent_item,
                    "end",
                    text=f"📄  {node['name']}",
                    values=(self.format_size(node["size"]), "Fichier"),
                    tags=(tag,),
                )
                self._file_count += 1
                self._total_bytes += node["size"]

        if self._pending_ui:
            self.after(50, self._flush_pending_nodes)
        else:
            self._ui_flush_scheduled = False

    def _finish_scan(self):
        # Flush le reste
        self._flush_pending_nodes()

        if self._scan_cancelled:
            self.progress_bar.set(0)
            self.progress_label.configure(text="⏹  Analyse annulée")
        else:
            self.progress_bar.set(1.0)
            self.progress_label.configure(text="✅  Analyse terminée — 100%")
        self.progress_detail.configure(text="")
        self.stats_label.configure(
            text=(
                f"{self.format_size(self._total_bytes)}  •  "
                f"{self._file_count:,} fichiers  •  {self._dir_count:,} dossiers"
            )
        )
        self.new_directory_button.configure(state="normal")
        self.cancel_button.pack_forget()
        self.after(2000, self._hide_progress)

    def _hide_progress(self):
        self.progress_container.pack_forget()

    # ==================================================
    # SIZE HELPERS
    # ==================================================

    def get_size_tag(self, size: int) -> str:
        gb = 1024 ** 3
        if size >= 100 * gb:
            return "critical"
        if size >= 10 * gb:
            return "large"
        if size >= gb:
            return "medium"
        return "small"

    def format_size(self, size: int) -> str:
        units = ["B", "KB", "MB", "GB", "TB"]
        s = float(size)
        for unit in units:
            if s < 1024:
                return f"{s:.2f} {unit}"
            s /= 1024
        return f"{s:.2f} PB"