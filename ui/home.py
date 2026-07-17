import customtkinter as ctk

from tkinter import filedialog, ttk

from core.directories import DirectoryManager

import threading

class Home(ctk.CTk):

    def __init__(self):

        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title("Disk Analyzer")

        self.center_window(1500,900)

        self.directory_manager = None

        self.configure(
            fg_color="#0F1117"
        )

        self.create_menu()

        self.create_main_frame()
    def center_window(
    self,
    width: int,
    height: int
    ) -> None:

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        x = (screen_width - width) // 2
        y = (screen_height - height) // 2

        self.geometry(
            f"{width}x{height}+{x}+{y}"
        )
    # ==================================================
    # MENU
    # ==================================================

    def create_menu(self):

        self.menu_bar = ctk.CTkFrame(
            self,
            fg_color="#151821",
            corner_radius=0
        )

        self.menu_bar.pack(
            fill="x",
            padx=0,
            pady=0
        )

        self.new_directory_button = ctk.CTkButton(
            self.menu_bar,
            text="📂  Nouveau dossier",
            command=self.select_directory,
            font=("Segoe UI", 12),
            height=38,
            corner_radius=8
        )

        self.new_directory_button.pack(
            side="left",
            padx=15,
            pady=10
        )

    # ==================================================
    # MAIN FRAME
    # ==================================================

    def create_main_frame(self):

        self.main_frame = ctk.CTkFrame(
            self,
            fg_color="#151821",
            corner_radius=12
        )

        self.main_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15
        )

        self.tree_frame = ctk.CTkFrame(
            self.main_frame,
            fg_color="#151821"
        )

        self.tree_frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )
        self.loading_label = ctk.CTkLabel(
            self.main_frame,
            text="",
            font=("Segoe UI", 14)
        )

        self.loading_label.pack(
            pady=(10, 0)
        )
        self.progress_bar = ctk.CTkProgressBar(
            self.main_frame,
            mode="determinate",
            width=400
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(
            pady=10
        )

        self.progress_bar.pack_forget()
        self.create_treeview()

    # ==================================================
    # TREEVIEW
    # ==================================================

    def create_treeview(self):

        style = ttk.Style()

        style.theme_use(
            "clam"
        )

        style.configure(
            "Treeview",
            background="#1B1F2A",
            foreground="#E6EAF2",
            fieldbackground="#1B1F2A",
            borderwidth=0,
            rowheight=32,
            font=(
                "Segoe UI",
                11
            )
        )

        style.configure(
            "Treeview.Heading",
            background="#252A38",
            foreground="#FFFFFF",
            relief="flat",
            font=(
                "Segoe UI Semibold",
                11
            )
        )

        style.map(
            "Treeview",
            background=[
                (
                    "selected",
                    "#3B82F6"
                )
            ],
            foreground=[
                (
                    "selected",
                    "#FFFFFF"
                )
            ]
        )

        self.tree = ttk.Treeview(
            self.tree_frame,
            columns=(
                "size",
                "type"
            ),
            show="tree headings"
        )

        self.tree_scrollbar = ctk.CTkScrollbar(
            self.tree_frame,
            orientation="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=self.tree_scrollbar.set
        )

        self.tree.heading(
            "#0",
            text="Nom"
        )

        self.tree.heading(
            "size",
            text="Taille"
        )

        self.tree.heading(
            "type",
            text="Type"
        )

        self.tree.column(
            "#0",
            width=600,
            anchor="w"
        )

        self.tree.column(
            "size",
            width=160,
            anchor="e"
        )

        self.tree.column(
            "type",
            width=120,
            anchor="center"
        )
        
        self.tree.tag_configure(
            "critical",
            foreground="#FF4D6D"
        )

        self.tree.tag_configure(
            "large",
            foreground="#FF9F43"
        )

        self.tree.tag_configure(
            "medium",
            foreground="#FFD166"
        )

        self.tree.tag_configure(
            "small",
            foreground="#7BD88F"
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.tree_scrollbar.pack(
            side="right",
            fill="y"
        )

    # ==================================================
    # DIRECTORY SELECTION
    # ==================================================

    def select_directory(self):

        directory = filedialog.askdirectory()

        if not directory:

            return

        self.start_directory_scan(directory)

    def start_directory_scan(self, directory: str):

        self.loading_label.configure(
            text="🔍 Analyse du dossier en cours..."
        )

        self.progress_bar.pack(
            pady=10
        )

        self.progress_bar.set(0)

        self.new_directory_button.configure(
            state="disabled"
        )

        thread = threading.Thread(
            target=self.scan_directory,
            args=(directory,),
            daemon=True
        )

        thread.start()
    def scan_directory(self, directory: str):

        directory_manager = DirectoryManager(
            directory,
            progress_callback=self.update_progress
        )

        tree_data = directory_manager.build_tree()

        self.after(
            0,
            self.display_directory,
            directory_manager,
            tree_data
        )

    def update_progress(self, progress: float):

        self.after(
            0,
            self.progress_bar.set,
            progress
        )

        self.after(
            0,
            self.loading_label.configure,
            {
                "text": f"🔍 Analyse en cours... "
                        f"{progress * 100:.1f}%"
            }
        )
    # ==================================================
    # DISPLAY DIRECTORY
    # ==================================================

    def display_directory(
        self,
        directory_manager,
        tree_data
    ):

        self.directory_manager = directory_manager

        self.tree.delete(
            *self.tree.get_children()
        )

        self.insert_tree_node(
            parent="",
            node=tree_data
        )

        self.progress_bar.stop()

        self.progress_bar.pack_forget()

        self.loading_label.configure(
            text="✅ Analyse terminée"
        )

        self.new_directory_button.configure(
            state="normal"
        )
    # ==================================================
    # INSERT TREE NODE
    # ==================================================

    def insert_tree_node(
        self,
        parent,
        node
    ):

        tag = self.get_size_tag(
            node["size"]
        )

        item_id = self.tree.insert(
            parent,
            "end",
            text=f"📁  {node['name']}",
            values=(
                self.format_size(
                    node["size"]
                ),
                "Dossier"
            ),
            tags=(
                tag,
            ),
            open=False
        )

        for child in node["children"]:

            child_tag = self.get_size_tag(
                child["size"]
            )

            if child["type"] == "directory":

                self.insert_tree_node(
                    parent=item_id,
                    node=child
                )

            else:

                self.tree.insert(
                    item_id,
                    "end",
                    text=f"📄  {child['name']}",
                    values=(
                        self.format_size(
                            child["size"]
                        ),
                        "Fichier"
                    ),
                    tags=(
                        child_tag,
                    )
                )

    # ==================================================
    # SIZE COLOR
    # ==================================================

    def get_size_tag(
        self,
        size: int
    ) -> str:

        gigabyte = 1024 ** 3

        if size >= 100 * gigabyte:

            return "critical"

        if size >= 10 * gigabyte:

            return "large"

        if size >= gigabyte:

            return "medium"

        return "small"

    # ==================================================
    # FORMAT SIZE
    # ==================================================

    def format_size(
        self,
        size: int
    ) -> str:

        units = [
            "B",
            "KB",
            "MB",
            "GB",
            "TB"
        ]

        size = float(
            size
        )

        for unit in units:

            if size < 1024:

                return f"{size:.2f} {unit}"

            size /= 1024

        return f"{size:.2f} PB"