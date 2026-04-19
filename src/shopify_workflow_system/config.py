from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AppPaths:
    root: Path
    artifacts_dir: Path
    exports_dir: Path
    library_dir: Path
    state_dir: Path
    db_path: Path
    lancedb_dir: Path

    @classmethod
    def from_root(cls, root: Path) -> "AppPaths":
        state_dir = root / "state"
        return cls(
            root=root,
            artifacts_dir=root / "artifacts",
            exports_dir=root / "exports",
            library_dir=root / "library",
            state_dir=state_dir,
            db_path=state_dir / "workflow.db",
            lancedb_dir=state_dir / "lancedb",
        )

    def ensure(self) -> None:
        for path in (
            self.artifacts_dir,
            self.exports_dir,
            self.library_dir,
            self.state_dir,
            self.lancedb_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)
