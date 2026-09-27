import os
from pathlib import Path

ROOT = Path(os.environ.get("SPARKLAB_HOME", Path(__file__).resolve().parent.parent))
DATA = ROOT / "data"
RAW = DATA / "raw"
LAKE = DATA / "lake"
CHECKPOINTS = DATA / "checkpoints"
STREAM_IN = DATA / "stream_in"
PROGRESS_DB = Path(os.environ.get("SPARKLAB_PROGRESS_DB", DATA / "progress.db"))
TOOLS = ROOT / "tools"


def ensure_env() -> None:
    """Configura JAVA_HOME/HADOOP_HOME caso o notebook/processo nao tenha vindo do env.ps1."""
    jdk = TOOLS / "jdk-21"
    hadoop = TOOLS / "hadoop"
    if jdk.exists():
        os.environ["JAVA_HOME"] = str(jdk)
    if hadoop.exists():
        os.environ["HADOOP_HOME"] = str(hadoop)
    extra = [str(jdk / "bin"), str(hadoop / "bin")]
    path = os.environ.get("PATH", "")
    missing = [p for p in extra if p not in path]
    if missing:
        os.environ["PATH"] = os.pathsep.join(missing + [path])
    import sys
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
