from asyncio import CancelledError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from whatsapp_api_client_python.API import GreenAPI
from whatsapp_api_client_python.response import Response


class UploadFileAsyncTests(IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "sample.png"
        self.api = GreenAPI("123", "example", media="https://media.example")
        self.addCleanup(self.api.session.close)
        self.response = Response(200, '{"urlFile": "example"}')
        self.api.raw_request_async = AsyncMock(return_value=self.response)

    async def test_posts_binary_and_empty_files_as_bytes(self):
        for content in (b"\x89PNG\r\n\x00\xff", b""):
            with self.subTest(content=content):
                self.path.write_bytes(content)
                self.api.raw_request_async.reset_mock()

                result = await self.api.sending.uploadFileAsync(str(self.path))

                self.assertIs(result, self.response)
                self.api.raw_request_async.assert_awaited_once_with(
                    method="POST",
                    url="https://media.example/waInstance123/uploadFile/example",
                    data=content,
                    headers={"Content-Type": "image/png", "GA-Filename": "sample.png"}
                )

    async def test_missing_file_does_not_start_a_request(self):
        with self.assertRaises(FileNotFoundError):
            await self.api.sending.uploadFileAsync(str(self.path))
        self.api.raw_request_async.assert_not_awaited()

    async def test_cancelled_read_closes_file_without_uploading(self):
        with patch("whatsapp_api_client_python.tools.sending.aiofiles.open") as opened:
            handle = opened.return_value
            handle.__aenter__.return_value.read = AsyncMock(side_effect=CancelledError)
            with self.assertRaises(CancelledError):
                await self.api.sending.uploadFileAsync(str(self.path))

        handle.__aexit__.assert_awaited_once()
        self.api.raw_request_async.assert_not_awaited()
