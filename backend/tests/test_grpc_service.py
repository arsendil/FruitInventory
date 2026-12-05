from datetime import datetime, timezone
import unittest
from unittest.mock import patch

import grpc

from app.generated import fruit_inventory_pb2 as pb
from app.grpc_service import InventoryService


class RpcAborted(Exception):
    def __init__(self, code, details):
        self.code = code
        self.details = details


class FakeContext:
    def __init__(self, metadata=()):
        self._metadata = metadata

    def invocation_metadata(self):
        return self._metadata

    def abort(self, code, details):
        raise RpcAborted(code, details)


class InventoryServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = InventoryService()

    @patch.object(InventoryService, "_authenticated_user")
    @patch("app.grpc_service.fruit_repository.list_fruits")
    def test_list_fruits_returns_proto_messages(self, list_fruits, authenticated_user):
        list_fruits.return_value = [{"id": 1, "name": "Apple", "quantity_grams": 1250}]

        response = self.service.ListFruits(pb.ListFruitsRequest(), FakeContext())

        self.assertEqual(response.fruits[0].name, "Apple")
        self.assertEqual(response.fruits[0].quantity_grams, 1250)

    @patch.object(InventoryService, "_require_roles")
    @patch("app.grpc_service.fruit_repository.create_fruit")
    def test_create_fruit_maps_validation_error(self, create_fruit, require_roles):
        create_fruit.side_effect = ValueError("Fruit name cannot be empty")

        with self.assertRaises(RpcAborted) as raised:
            self.service.CreateFruit(pb.CreateFruitRequest(), FakeContext())

        self.assertEqual(raised.exception.code, grpc.StatusCode.INVALID_ARGUMENT)

    @patch("app.grpc_service.fruit_repository.change_stock")
    @patch("app.grpc_service.session_repository.get_user_by_token")
    def test_change_stock_uses_authenticated_token(self, get_user_by_token, change_stock):
        get_user_by_token.return_value = {"id": 7, "username": "operator"}
        change_stock.return_value = {
            "fruit": {"id": 1, "name": "Apple", "quantity_grams": 500},
            "movement": {},
        }

        response = self.service.ChangeStock(
            pb.ChangeStockRequest(
                fruit_id=1,
                type=pb.MOVEMENT_TYPE_DISPATCH,
                quantity_grams=250,
            ),
            FakeContext((("authorization", "Bearer test-token"),)),
        )

        self.assertEqual(response.fruit.quantity_grams, 500)
        self.assertEqual(change_stock.call_args.kwargs["user_id"], 7)
        self.assertEqual(change_stock.call_args.kwargs["movement_type"], "dispatch")

    @patch("app.grpc_service.session_repository.create_session")
    @patch("app.grpc_service.user_repository.authenticate_user")
    def test_login_creates_and_returns_token(self, authenticate_user, create_session):
        authenticate_user.return_value = {
            "id": 7,
            "username": "operator",
            "role": "operator",
        }
        create_session.return_value = (
            "test-token",
            {"expires_at": datetime(2026, 1, 2, tzinfo=timezone.utc)},
        )

        response = self.service.Login(
            pb.LoginRequest(username="operator", password="password"),
            FakeContext(),
        )

        self.assertEqual(response.access_token, "test-token")
        self.assertEqual(response.user.username, "operator")

    @patch.object(InventoryService, "_authenticated_user")
    @patch("app.grpc_service.fruit_repository.list_movements")
    def test_list_movements_maps_database_rows(self, list_movements, authenticated_user):
        list_movements.return_value = [
            {
                "id": 3,
                "fruit_id": 1,
                "fruit_name": "Apple",
                "movement_type": "receive",
                "quantity_grams": 750,
                "note": "Morning delivery",
                "performed_by": "manager",
                "created_at": datetime(2026, 1, 2, tzinfo=timezone.utc),
            }
        ]

        response = self.service.ListMovements(pb.ListMovementsRequest(limit=10), FakeContext())

        self.assertEqual(response.movements[0].type, pb.MOVEMENT_TYPE_RECEIVE)
        self.assertEqual(response.movements[0].created_at_unix, 1767312000)


if __name__ == "__main__":
    unittest.main()
