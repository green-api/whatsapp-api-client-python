"""Notification acknowledgement without a provider account or HTTP traffic."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call

import pytest

from whatsapp_api_client_python.response import Response
from whatsapp_api_client_python.tools.receiving import Receiving
from whatsapp_api_client_python.tools.webhooks import Webhooks


@pytest.fixture
def client():
    """Use the real facades with a fake transport and an isolated polling flag."""
    api = SimpleNamespace(
        logger=Mock(), session=SimpleNamespace(headers={}),
        request=Mock(), requestAsync=AsyncMock(),
    )
    api.receiving = Receiving(api)
    api.webhooks = Webhooks(api)
    return api


@pytest.mark.asyncio
@pytest.mark.parametrize("receipt", [0, 1234567])
async def test_delete_notification_uses_the_same_path_without_a_body(client, receipt):
    url = "{{host}}/waInstance{{idInstance}}/deleteNotification/{{apiTokenInstance}}/" + str(receipt)
    error = Response(400, "invalid receipt")
    client.request.return_value = client.requestAsync.return_value = error

    assert client.receiving.deleteNotification(receipt) is error
    assert await client.receiving.deleteNotificationAsync(receipt) is error
    client.request.assert_called_once_with("DELETE", url)
    client.requestAsync.assert_awaited_once_with("DELETE", url)


EVENT = '{"receiptId": 42, "body": {"typeWebhook": "test"}}'


@pytest.mark.asyncio
async def test_stop_during_poll_finishes_handling_before_delete(client):
    order = []

    async def receive():
        await client.webhooks.stopReceivingNotificationsAsync()
        return Response(200, EVENT)

    async def handle(kind, body):
        await asyncio.sleep(0)
        order.append((kind, body))

    async def delete(receipt):
        order.append(("delete", receipt))
        return Response(200, '{"result": true}')

    client.receiving.receiveNotificationAsync = receive
    client.receiving.deleteNotificationAsync = delete
    await client.webhooks.startReceivingNotificationsAsync(handle)

    assert order == [("test", {"typeWebhook": "test"}), ("delete", 42)]


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [RuntimeError, asyncio.CancelledError])
async def test_unsuccessful_async_handler_leaves_receipt_alone(client, failure):
    client.receiving.receiveNotificationAsync = AsyncMock(side_effect=[Response(200, EVENT)])
    delete = client.receiving.deleteNotificationAsync = AsyncMock()
    handle = AsyncMock(side_effect=failure)

    with pytest.raises(failure):
        await client.webhooks.startReceivingNotificationsAsync(handle)

    delete.assert_not_awaited()


@pytest.mark.asyncio
async def test_malformed_event_is_not_acknowledged(client):
    client.requestAsync.return_value = Response(200, '{"receiptId": 42, "body": {}}')
    handle = Mock()

    with pytest.raises(KeyError, match="typeWebhook"):
        await client.webhooks.startReceivingNotificationsAsync(handle)

    handle.assert_not_called()
    client.requestAsync.assert_awaited_once_with(
        "GET", "{{host}}/waInstance{{idInstance}}/receiveNotification/{{apiTokenInstance}}"
    )


@pytest.mark.asyncio
async def test_empty_poll_then_sync_handler_and_failed_deletion(client):
    client.requestAsync.side_effect = [
        Response(200, "null"), Response(200, EVENT), RuntimeError("delete failed"),
    ]
    handle = Mock(return_value=None)
    with pytest.raises(RuntimeError, match="delete failed"):
        await client.webhooks.startReceivingNotificationsAsync(handle)

    handle.assert_called_once_with("test", {"typeWebhook": "test"})
    poll = call("GET", "{{host}}/waInstance{{idInstance}}/receiveNotification/{{apiTokenInstance}}")
    assert client.requestAsync.await_args_list == [
        poll, poll, call("DELETE", "{{host}}/waInstance{{idInstance}}/deleteNotification/{{apiTokenInstance}}/42")
    ]
