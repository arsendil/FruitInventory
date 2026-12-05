from concurrent import futures
import logging

import grpc

from app.config import GRPC_HOST, GRPC_PORT
from app.generated import fruit_inventory_pb2_grpc as pb_grpc
from app.grpc_service import InventoryService


def create_server():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    pb_grpc.add_InventoryServiceServicer_to_server(InventoryService(), server)
    return server


def serve():
    server = create_server()
    address = f"{GRPC_HOST}:{GRPC_PORT}"
    if server.add_insecure_port(address) == 0:
        raise RuntimeError(f"Unable to bind gRPC server to {address}")

    server.start()
    logging.info("Fruit Inventory gRPC server is listening on %s", address)
    server.wait_for_termination()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    serve()
