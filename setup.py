from setuptools import setup

APP = ['gui_heygen.py']
DATA_FILES = [
    '启动视频生成器.command',
    'setup.md',
    'README_local.md',
    'bootstrap.sh',
    'manifest.yaml',
]

OPTIONS = {
    'argv_emulation': True,
    # Explicit packages to include (helps py2app dedupe correctly)
    # include vendored packages under vendor/ to ensure py2app collects them
    'packages': ['requests', 'jaraco', 'jaraco.text', 'vendor.jaraco', 'vendor.jaraco.text'],
    # Add any hidden imports here if py2app misses them, e.g. 'dotenv'
    # include charset_normalizer to satisfy requests' optional dependency
    'includes': ['dotenv', 'requests', 'charset_normalizer', 'jaraco', 'jaraco.text', 'vendor.jaraco', 'vendor.jaraco.text'],
    # Exclude some heavy or vendored packages that can cause duplicate
    # dist-info copy errors on mac filesystems during collection.
    'excludes': ['wheel', 'setuptools._vendor', 'pkg_resources._vendor'],
    # Force x86_64 arch to avoid py2app invoking codesign_adhoc for arm64/universal
    # (codesign may fail in this environment). Also disable automatic stripping
    # to reduce code-signature invalidation warnings during build.
    'arch': 'x86_64',
    'strip': False,
    'iconfile': None,
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
