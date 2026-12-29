from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase
from .consumers import PartyConsumer, DisplayConsumer
from .models import Room, Player, Question


class PartyFlowTests(TransactionTestCase):
    def test_round_scoring(self):
        room = Room.objects.create()
        Player.objects.create(room=room, token="host", name="هوست", host=True)
        Player.objects.create(room=room, token="guest", name="لاعب")
        Question.objects.create(category="general", text="عاصمة مصر؟", answers=["القاهرة"])

        async def scenario():
            async def connect(token):
                client = WebsocketCommunicator(PartyConsumer.as_asgi(), "/")
                client.scope["session"] = {"player_token": token}
                client.scope["url_route"] = {"kwargs": {"code": room.code}}
                connected, _ = await client.connect()
                self.assertTrue(connected)
                return client

            async def state_where(client, predicate):
                for _ in range(20):
                    message = await client.receive_json_from(timeout=5)
                    if message["type"] == "state" and predicate(message["state"]):
                        return message["state"]
                self.fail("Expected state not received")

            host = await connect("host")
            guest = await connect("guest")
            display = WebsocketCommunicator(DisplayConsumer.as_asgi(), "/")
            display.scope["url_route"] = {"kwargs": {"code": room.code}}
            connected, _ = await display.connect()
            self.assertTrue(connected)
            try:
                await host.send_json_to({"type": "open", "category": "general"})
                state = await state_where(guest, lambda s: s["round"] is not None)
                self.assertNotIn("text", state["round"])
                round_id = state["round"]["id"]
                await guest.send_json_to({"type": "answer", "round_id": round_id, "text": "القاهرة", "confidence": 8})
                await state_where(host, lambda s: s["round"] and s["round"]["count"] == 1)
                for _ in range(20):
                    message = await display.receive_json_from(timeout=5)
                    if message["state"]["recent"]:
                        break
                self.assertEqual(message["state"]["recent"][0]["name"], "لاعب")
                await host.send_json_to({"type": "reveal"})
                state = await state_where(guest, lambda s: s["round"] and s["round"]["revealed"])
                self.assertEqual(state["round"]["my_points"], 8)
                self.assertEqual(state["scores"][0]["score"], 8)
            finally:
                await host.disconnect()
                await guest.disconnect()
                await display.disconnect()

        async_to_sync(scenario)()
