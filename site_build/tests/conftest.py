from pathlib import Path

import pytest

from site_build.build import build
from site_build.config import CONTENT_DIR, SITE_DIR

if not (CONTENT_DIR / "site.json").exists():
    pytest.skip("no content/ snapshot", allow_module_level=True)


@pytest.fixture(scope="session")
def built_site(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("site")
    build(out=out)
    return out


@pytest.fixture(params=["built", "committed"])
def site_dirs(request, built_site) -> Path:
    if request.param == "built":
        return built_site
    if not (SITE_DIR / "index.html").exists():
        pytest.skip("site/ not committed")
    return SITE_DIR
