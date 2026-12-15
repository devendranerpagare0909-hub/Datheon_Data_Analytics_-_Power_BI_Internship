"""DATHON Task 3: customer cohort and churn analytics."""
import os
import tempfile
from pathlib import Path

# Avoid a writable-cache assumption in restricted sandboxes; respect user overrides.
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "dathon-matplotlib"))
