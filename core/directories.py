from pathlib import Path

from typing import Callable
class DirectoryManager:

    def __init__(
        self,
        directory: str,
        progress_callback: Callable[[float], None] | None = None
    ):
        self.directory = Path(directory)

        self.progress_callback = progress_callback

        self.total_items = 0
        self.processed_items = 0
    def count_items(self) -> int:

        total_items = 0

        for item in self.directory.rglob("*"):

            try:

                if item.is_file() or item.is_dir():
                    total_items += 1

            except OSError:

                continue

        return total_items
    
    def update_progress(self):

        self.processed_items += 1

        if self.progress_callback is None:
            return

        if self.total_items == 0:
            return

        progress = (
            self.processed_items
            / self.total_items
        )

        self.progress_callback(
            progress
        )


    def build_tree(self, directory: Path | None = None) -> dict:
        """
        Construit récursivement l'arbre complet du dossier.
        """

        if directory is None:

            directory = self.directory

            self.total_items = self.count_items()

            self.processed_items = 0

        children = []
        total_size = 0

        try:
            items = list(directory.iterdir())

        except (PermissionError, OSError):
            return {
                "name": directory.name,
                "path": directory,
                "type": "directory",
                "size": 0,
                "children": []
            }

        for item in items:

            try:

                if item.is_file():

                    size = item.stat().st_size

                    children.append({
                        "name": item.name,
                        "path": item,
                        "type": "file",
                        "size": size,
                        "children": []
                    })

                    total_size += size
                    self.update_progress()

                elif item.is_dir():

                    child_tree = self.build_tree(item)

                    children.append(child_tree)

                    total_size += child_tree["size"]
                    self.update_progress()

            except (PermissionError, OSError):

                continue

        children.sort(
            key=lambda item: item["size"],
            reverse=True
        )

        return {
            "name": directory.name,
            "path": directory,
            "type": "directory",
            "size": total_size,
            "children": children
        }