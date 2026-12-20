from pathlib import Path
from typing import Callable
import os
import threading
import time


class DirectoryManager:
    """
    Scan progressif : chaque nœud est émis via `node_callback` dès qu'il est
    prêt, sans attendre la fin de l'arbre complet.
    """

    def __init__(
        self,
        directory: str,
        progress_callback: Callable[[float, int, int], None] | None = None,
        node_callback: Callable[[dict, str], None] | None = None,
    ):
        self.directory = Path(directory)
        self.progress_callback = progress_callback
        self.node_callback = node_callback   # (node_dict, parent_tree_id)

        self._lock = threading.Lock()
        self._processed = 0
        self._total = 0
        self._cancelled = False
        self._last_tick_at = 0.0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Lance le scan dans le thread courant (à appeler depuis un Thread)."""
        self._total = self._estimate_total(self.directory)
        self._processed = 0
        self._scan(self.directory, parent_id="")

        # Signale 100 % à la fin
        if self.progress_callback and not self._cancelled:
            self.progress_callback(1.0, self._processed, self._total)

    def cancel(self) -> None:
        self._cancelled = True

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _estimate_total(self, directory: Path) -> int:
        """Comptage rapide sur 1 niveau pour initialiser la barre (le reste
        est extrapolé dynamiquement par `_tick`, pas de double parcours)."""
        try:
            with os.scandir(directory) as it:
                return max(sum(1 for _ in it), 1)
        except (PermissionError, OSError):
            return 1

    def _scan(self, directory: Path, parent_id: str) -> int:
        """
        Scanne `directory`, émet les fichiers individuellement puis le nœud
        dossier une fois ses enfants connus. Retourne la taille totale.
        """
        if self._cancelled:
            return 0

        try:
            entries = list(os.scandir(directory))
        except (PermissionError, OSError):
            # Dossier inaccessible : on émet quand même un nœud vide
            empty = {
                "name": directory.name,
                "path": str(directory),
                "type": "directory",
                "size": 0,
                "children": [],
            }
            if self.node_callback:
                self.node_callback(empty, parent_id)
            return 0

        # --- Insérer le dossier parent IMMÉDIATEMENT (taille provisoire 0) ---
        node_id = f"{parent_id}/{directory.name}"
        dir_node = {
            "name": directory.name,
            "path": str(directory),
            "type": "directory",
            "size": 0,          # mis à jour après
            "_id": node_id,
        }
        if self.node_callback:
            self.node_callback(dir_node, parent_id)

        total_size = 0
        subdirs = []

        # `scandir` garde le résultat du `stat()` en cache (un seul appel
        # système par entrée au lieu de iterdir + is_file + stat séparés).
        for entry in entries:
            if self._cancelled:
                break
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
            except OSError:
                continue

            if is_dir:
                subdirs.append(entry)
                continue

            try:
                size = entry.stat(follow_symlinks=False).st_size
            except (PermissionError, OSError):
                size = 0

            file_node = {
                "name": entry.name,
                "path": entry.path,
                "type": "file",
                "size": size,
                "_parent_id": node_id,
            }
            total_size += size

            if self.node_callback:
                self.node_callback(file_node, node_id)

            self._tick()

        # --- Sous-dossiers : récursion ---
        for d in subdirs:
            if self._cancelled:
                break
            child_size = self._scan(Path(d.path), node_id)
            total_size += child_size
            self._tick()

        # --- Met à jour la taille du dossier dans l'UI ---
        if self.node_callback and not self._cancelled:
            update_node = {
                "name": directory.name,
                "path": str(directory),
                "type": "directory_update",   # signal spécial pour refresh taille
                "size": total_size,
                "_id": node_id,
            }
            self.node_callback(update_node, parent_id)

        return total_size

    # Intervalle minimal entre deux notifications UI : sur un arbre de
    # centaines de milliers de fichiers, notifier à chaque fichier sature
    # la boucle Tk (`after()` par item) et ralentit le scan lui-même.
    _TICK_INTERVAL = 0.05

    def _tick(self, n: int = 1) -> None:
        with self._lock:
            self._processed += n
            # Étend dynamiquement l'estimation si on dépasse
            if self._processed > self._total:
                self._total = int(self._processed * 1.2)

            now = time.monotonic()
            if now - self._last_tick_at < self._TICK_INTERVAL:
                return
            self._last_tick_at = now

            progress = min(self._processed / self._total, 0.99)
            processed = self._processed
            total = self._total

        if self.progress_callback:
            self.progress_callback(progress, processed, total)