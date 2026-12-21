set -eu
q=target/review/a6-inertia-frame
maturin build --locked --release --offline --out "$q/wheels" -i "$(command -v python)"
uv pip install --offline --no-deps --target "$q/wheel-site" "$q"/wheels/*.whl
sha256sum "$q"/wheels/*.whl "$q"/wheel-site/solidgrad/*.so
python -I - "$q/wheel-site" <<'PY'
from pathlib import Path
import sys,runpy
site=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(site))
from solidgrad import _solidgrad
assert Path(_solidgrad.__file__).resolve().is_relative_to(site)
runpy.run_path("validation/idr/compatibility.py",run_name="__main__")
PY
