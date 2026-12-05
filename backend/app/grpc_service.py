import grpc

from app import fruit_repository, session_repository, user_repository
from app.generated import fruit_inventory_pb2 as pb
from app.generated import fruit_inventory_pb2_grpc as pb_grpc


class InventoryService(pb_grpc.InventoryServiceServicer):
    def ListFruits(self, request, context):
        self._authenticated_user(context)

        try:
            rows = fruit_repository.list_fruits()
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to list fruits")

        return pb.ListFruitsResponse(fruits=[self._fruit_message(row) for row in rows])

    def Login(self, request, context):
        try:
            user = user_repository.authenticate_user(request.username, request.password)
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to authenticate user")

        if user is None:
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Invalid username or password",
            )

        try:
            token, session = session_repository.create_session(user["id"])
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to create session")

        return pb.LoginResponse(
            access_token=token,
            user=pb.User(
                id=user["id"],
                username=user["username"],
                role=user["role"],
            ),
            expires_at_unix=int(session["expires_at"].timestamp()),
        )

    def Logout(self, request, context):
        token = self._bearer_token(context)

        try:
            revoked = session_repository.revoke_session(token)
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to end session")

        if not revoked:
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Session is invalid or already closed",
            )

        return pb.LogoutResponse()

    def CreateFruit(self, request, context):
        self._require_roles(context, "admin", "manager")

        try:
            fruit = fruit_repository.create_fruit(
                request.name, request.initial_quantity_grams
            )
        except ValueError as error:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to create fruit")

        return self._fruit_message(fruit)

    def ChangeStock(self, request, context):
        user = self._authenticated_user(context)
        movement_type = self._movement_type(request.type, context)

        try:
            result = fruit_repository.change_stock(
                fruit_id=request.fruit_id,
                user_id=user["id"],
                movement_type=movement_type,
                quantity_grams=request.quantity_grams,
                note=request.note,
            )
        except ValueError as error:
            status = (
                grpc.StatusCode.NOT_FOUND
                if str(error) == "Fruit not found"
                else grpc.StatusCode.FAILED_PRECONDITION
                if str(error) == "Insufficient stock"
                else grpc.StatusCode.INVALID_ARGUMENT
            )
            context.abort(status, str(error))
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to change stock")

        return pb.StockChangeResponse(fruit=self._fruit_message(result["fruit"]))

    def ListMovements(self, request, context):
        self._authenticated_user(context)

        try:
            rows = fruit_repository.list_movements(request.limit or 100)
        except ValueError as error:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to list movements")

        return pb.ListMovementsResponse(
            movements=[
                pb.Movement(
                    id=row["id"],
                    fruit_id=row["fruit_id"],
                    fruit_name=row["fruit_name"],
                    type=self._movement_enum(row["movement_type"]),
                    quantity_grams=row["quantity_grams"],
                    note=row["note"],
                    performed_by=row["performed_by"],
                    created_at_unix=int(row["created_at"].timestamp()),
                )
                for row in rows
            ]
        )

    @staticmethod
    def _fruit_message(row):
        return pb.Fruit(
            id=row["id"], name=row["name"], quantity_grams=row["quantity_grams"]
        )

    @staticmethod
    def _movement_enum(movement_type):
        return (
            pb.MOVEMENT_TYPE_RECEIVE
            if movement_type == "receive"
            else pb.MOVEMENT_TYPE_DISPATCH
        )

    @staticmethod
    def _movement_type(movement_type, context):
        if movement_type == pb.MOVEMENT_TYPE_RECEIVE:
            return "receive"
        if movement_type == pb.MOVEMENT_TYPE_DISPATCH:
            return "dispatch"
        context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Movement type is required")

    def _authenticated_user(self, context):
        token = self._bearer_token(context)

        try:
            user = session_repository.get_user_by_token(token)
        except Exception:
            context.abort(grpc.StatusCode.INTERNAL, "Unable to validate session")

        if user is None:
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Session is invalid or expired",
            )

        return user

    def _require_roles(self, context, *allowed_roles):
        user = self._authenticated_user(context)
        if user["role"] not in allowed_roles:
            context.abort(
                grpc.StatusCode.PERMISSION_DENIED,
                "Your role is not allowed to perform this action",
            )

        return user

    @staticmethod
    def _bearer_token(context):
        metadata = dict(context.invocation_metadata())
        authorization = metadata.get("authorization", "")
        prefix = "Bearer "

        if not authorization.startswith(prefix):
            context.abort(grpc.StatusCode.UNAUTHENTICATED, "Bearer token is required")

        token = authorization[len(prefix):].strip()
        if not token:
            context.abort(grpc.StatusCode.UNAUTHENTICATED, "Bearer token is required")

        return token
