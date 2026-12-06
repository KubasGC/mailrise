"""
Tests for the router module.
"""

import os

from apprise import NotifyImageSize, NotifyType

from mailrise.router import DEFAULT_ASSET


def test_default_asset() -> None:
    """The default asset must load and point at the bundled Mailrise icons."""
    for notify_type in NotifyType:
        path = DEFAULT_ASSET.image_path(notify_type, NotifyImageSize.XY_256)
        assert path is not None
        assert os.path.isfile(path)
        assert os.path.basename(path) == f'mailrise-{notify_type.value}-256x256.png'

    url = DEFAULT_ASSET.image_url(NotifyType.INFO, NotifyImageSize.XY_72)
    assert url is not None
    assert url.endswith('/mailrise-info-72x72.png')
    assert DEFAULT_ASSET.app_id == 'Mailrise'
