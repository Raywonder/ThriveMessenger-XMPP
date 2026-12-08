import ast
import asyncio
import logging
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest


class FailedDownload:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        pass

    def get(self, _):
        return self

    status = 404


def download_method():
    source = Path(__file__).resolve().parents[1] / "xmpp_client.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "XMPPClient")
    fn = next(node for node in cls.body if isinstance(node, ast.AsyncFunctionDef) and node.name == "_async_download_file")
    namespace = dict(
        aiohttp=SimpleNamespace(ClientSession=FailedDownload),
        is_encrypted_url=lambda _: False,
        log=logging.getLogger(__name__),
        os=os,
        tempfile=tempfile,
        _quiet_remove=os.unlink,
    )
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(source), "exec"), namespace)
    return namespace[fn.name]


class DownloadCleanupTests(unittest.TestCase):
    def test_non_success_response_leaves_no_partial_file(self):
        with tempfile.TemporaryDirectory() as directory:
            result = asyncio.run(download_method()(None, "https://example.invalid/file", directory, "file.txt"))
            self.assertEqual(result, (None, "Download failed (404)"))
            self.assertEqual(list(Path(directory).iterdir()), [])
