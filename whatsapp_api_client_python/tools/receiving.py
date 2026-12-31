from typing import Optional, TYPE_CHECKING

from ..response import Response

if TYPE_CHECKING:
    from ..API import GreenApi


def _delete_notification_url(receipt_id: int) -> str:
    """Build the DELETE template with the queue receipt in the path."""
    return "{{host}}/waInstance{{idInstance}}/deleteNotification/{{apiTokenInstance}}/" + str(receipt_id)


class Receiving:
    def __init__(self, api: "GreenApi"):
        self.api = api

    def receiveNotification(self, receiveTimeout: Optional[int] = None) -> Response:
        """
        The method is aimed for receiving one incoming notification
        from the notifications queue.

        https://green-api.com/en/docs/api/receiving/technology-http-api/ReceiveNotification/
        """

        url = (
            "{{host}}/waInstance{{idInstance}}/"
            "receiveNotification/{{apiTokenInstance}}"
        )
        if receiveTimeout is not None:
            url = f"{url}?receiveTimeout={receiveTimeout}"

        return self.api.request("GET", url)

    async def receiveNotificationAsync(self, receiveTimeout: Optional[int] = None) -> Response:
        url = "{{host}}/waInstance{{idInstance}}/receiveNotification/{{apiTokenInstance}}"
        if receiveTimeout is not None:
            url = f"{url}?receiveTimeout={receiveTimeout}"

        return await self.api.requestAsync("GET", url)

    def deleteNotification(self, receiptId: int) -> Response:
        """
        The method is aimed for deleting an incoming notification from
        the notification queue.

        https://green-api.com/en/docs/api/receiving/technology-http-api/DeleteNotification/
        """

        return self.api.request("DELETE", _delete_notification_url(receiptId))

    async def deleteNotificationAsync(self, receiptId: int) -> Response:
        """Delete the received notification using the same URL as the sync method."""
        return await self.api.requestAsync("DELETE", _delete_notification_url(receiptId))

    def downloadFile(self, chatId: str, idMessage: str) -> Response:
        """
        The method is aimed for downloading incoming and outgoing files.

        https://green-api.com/en/docs/api/receiving/files/DownloadFile/
        """

        request_body = locals()
        request_body.pop("self")

        return self.api.request(
            "POST", (
                "{{host}}/waInstance{{idInstance}}/"
                "downloadFile/{{apiTokenInstance}}"
            ), request_body
        )

    async def downloadFileAsync(self, chatId: str, idMessage: str) -> Response:
        request_body = locals()
        request_body.pop("self")

        return await self.api.requestAsync(
            "POST",
            "{{host}}/waInstance{{idInstance}}/downloadFile/{{apiTokenInstance}}",
            request_body
        )
