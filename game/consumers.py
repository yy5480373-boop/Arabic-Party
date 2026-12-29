from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from game.models import Room
from . import services


class PartyConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.code = self.scope["url_route"]["kwargs"]["code"]
        token = self.scope["session"].get("player_token", "")
        self.player_pk = await database_sync_to_async(services.player_id)(self.code, token)
        if not self.player_pk:
            await self.close(code=4403)
            return
        self.group = "party_" + self.code
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self.channel_layer.group_send(self.group, {"type": "room.changed"})

    async def disconnect(self, close_code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def send_state(self):
        state = await database_sync_to_async(services.snapshot)(self.code, self.player_pk)
        await self.send_json({"type": "state", "state": state})

    async def receive_json(self, content, **kwargs):
        if not isinstance(content, dict):
            await self.send_json({"type": "error", "message": "طلب غير صحيح."})
            return
        try:
            await database_sync_to_async(services.action)(self.code, self.player_pk, content)
        except (ValueError, TypeError):
            import sys
            error = sys.exc_info()[1]
            await self.send_json({"type": "error", "message": str(error) if isinstance(error, ValueError) else "طلب غير صحيح."})
            return
        await self.channel_layer.group_send(self.group, {"type": "room.changed"})

    async def room_changed(self, event):
        await self.send_state()


class DisplayConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.code = self.scope["url_route"]["kwargs"]["code"]
        exists = await database_sync_to_async(lambda: Room.objects.filter(code=self.code).exists())()
        if not exists:
            await self.close(code=4404)
            return
        self.group = "party_" + self.code
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        await self.send_state()

    async def disconnect(self, close_code):
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def send_state(self):
        state = await database_sync_to_async(services.display_snapshot)(self.code)
        await self.send_json({"type": "display", "state": state})

    async def room_changed(self, event):
        await self.send_state()

    async def receive_json(self, content, **kwargs):
        pass

