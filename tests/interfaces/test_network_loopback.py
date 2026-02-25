"""
Loopback tests for tmtc.interfaces.network package.

Tests TCP and UDP communication on localhost.
"""

import time
import threading
import pytest
from tmtc.interfaces.network import NetworkConfig, NetworkHandler, Protocol, Role


class TestTCPLoopback:
    """Test TCP client/server communication on localhost."""

    def test_tcp_echo(self):
        """Test TCP echo server and client."""
        # Shared state
        received_data = []
        server_received = []
        client_connected = threading.Event()

        # Server configuration
        server_config = NetworkConfig(
            protocol=Protocol.TCP,
            host='127.0.0.1',
            port=18888,
            role=Role.SERVER,
            timeout=1.0
        )

        # Client configuration
        client_config = NetworkConfig(
            protocol=Protocol.TCP,
            host='127.0.0.1',
            port=18888,
            role=Role.CLIENT,
            timeout=1.0
        )

        # Create server
        server = NetworkHandler(server_config)

        # Server callbacks
        def on_server_data(data, addr):
            """Echo back received data."""
            server_received.append(data)
            server.send(data, addr)  # Echo back

        def on_client_connected(addr):
            """Client connected."""
            print(f"Server: Client connected from {addr}")
            client_connected.set()

        server.add_data_callback(on_server_data)
        server.add_connection_callback(on_client_connected)

        # Start server
        assert server.connect(), "Failed to start server"
        time.sleep(0.1)

        # Create client
        client = NetworkHandler(client_config)

        # Client callback
        def on_client_data(data):
            """Receive echoed data."""
            received_data.append(data)

        client.add_data_callback(on_client_data)

        # Connect client
        assert client.connect(), "Failed to connect client"

        # Wait for connection
        assert client_connected.wait(timeout=2.0), "Client did not connect"
        time.sleep(0.1)

        # Send data from client
        test_data = b"Hello TCP Server!"
        assert client.send(test_data), "Failed to send data"

        # Wait for echo
        time.sleep(0.2)

        # Verify
        assert len(server_received) == 1, "Server did not receive data"
        assert server_received[0] == test_data, "Server received incorrect data"
        assert len(received_data) == 1, "Client did not receive echo"
        assert received_data[0] == test_data, "Client received incorrect echo"

        # Cleanup
        client.disconnect()
        server.disconnect()

    def test_tcp_multiple_messages(self):
        """Test multiple messages over TCP."""
        received_count = [0]
        all_received = threading.Event()

        # Server
        server_config = NetworkConfig(
            protocol=Protocol.TCP,
            host='127.0.0.1',
            port=18889,
            role=Role.SERVER,
            timeout=1.0
        )

        server = NetworkHandler(server_config)

        def on_data(data, addr):
            received_count[0] += 1
            if received_count[0] >= 5:
                all_received.set()

        server.add_data_callback(on_data)
        assert server.connect()
        time.sleep(0.1)

        # Client
        client_config = NetworkConfig(
            protocol=Protocol.TCP,
            host='127.0.0.1',
            port=18889,
            role=Role.CLIENT,
            timeout=1.0
        )

        client = NetworkHandler(client_config)
        assert client.connect()
        time.sleep(0.1)

        # Send multiple messages
        for i in range(5):
            assert client.send(f"Message {i}".encode())
            time.sleep(0.05)

        # Wait for all messages
        assert all_received.wait(timeout=2.0), "Did not receive all messages"
        assert received_count[0] == 5

        # Cleanup
        client.disconnect()
        server.disconnect()


class TestUDPLoopback:
    """Test UDP client/server communication on localhost."""

    def test_udp_echo(self):
        """Test UDP echo server and client."""
        received_data = []
        server_received = []

        # Server configuration
        server_config = NetworkConfig(
            protocol=Protocol.UDP,
            host='127.0.0.1',
            port=19999,
            role=Role.SERVER,
            timeout=1.0
        )

        # Client configuration
        client_config = NetworkConfig(
            protocol=Protocol.UDP,
            host='127.0.0.1',
            port=19999,
            role=Role.CLIENT,
            timeout=1.0
        )

        # Create server
        server = NetworkHandler(server_config)

        # Server callback
        def on_server_data(data, addr):
            """Echo back received data."""
            server_received.append(data)
            server.send(data, addr)  # Echo back

        server.add_data_callback(on_server_data)

        # Start server
        assert server.connect(), "Failed to start server"
        time.sleep(0.1)

        # Create client
        client = NetworkHandler(client_config)

        # Client callback
        def on_client_data(data, addr):
            """Receive echoed data."""
            received_data.append(data)

        client.add_data_callback(on_client_data)

        # Initialize client
        assert client.connect(), "Failed to initialize client"
        time.sleep(0.1)

        # Send data from client
        test_data = b"Hello UDP Server!"
        assert client.send(test_data), "Failed to send data"

        # Wait for echo
        time.sleep(0.2)

        # Verify
        assert len(server_received) == 1, "Server did not receive data"
        assert server_received[0] == test_data, "Server received incorrect data"
        assert len(received_data) == 1, "Client did not receive echo"
        assert received_data[0] == test_data, "Client received incorrect echo"

        # Cleanup
        client.disconnect()
        server.disconnect()


class TestStatistics:
    """Test statistics tracking."""

    def test_tcp_statistics(self):
        """Test TCP statistics."""
        # Server
        server_config = NetworkConfig(
            protocol=Protocol.TCP,
            host='127.0.0.1',
            port=18887,
            role=Role.SERVER
        )

        server = NetworkHandler(server_config)
        server.add_data_callback(lambda data, addr: server.send(data, addr))
        assert server.connect()
        time.sleep(0.1)

        # Client
        client_config = NetworkConfig(
            protocol=Protocol.TCP,
            host='127.0.0.1',
            port=18887,
            role=Role.CLIENT
        )

        client = NetworkHandler(client_config)
        assert client.connect()
        time.sleep(0.1)

        # Send data
        test_data = b"Test statistics"
        client.send(test_data)
        time.sleep(0.2)

        # Check statistics
        client_stats = client.get_statistics()
        assert client_stats['bytes_sent'] == len(test_data)
        assert client_stats['bytes_received'] == len(test_data)

        server_stats = server.get_statistics()
        assert server_stats['bytes_received'] == len(test_data)
        assert server_stats['bytes_sent'] == len(test_data)
        assert server_stats['active_clients'] == 1

        # Cleanup
        client.disconnect()
        server.disconnect()

    def test_udp_statistics(self):
        """Test UDP statistics."""
        # Server
        server_config = NetworkConfig(
            protocol=Protocol.UDP,
            host='127.0.0.1',
            port=19997,
            role=Role.SERVER
        )

        server = NetworkHandler(server_config)
        assert server.connect()
        time.sleep(0.1)

        # Client
        client_config = NetworkConfig(
            protocol=Protocol.UDP,
            host='127.0.0.1',
            port=19997,
            role=Role.CLIENT
        )

        client = NetworkHandler(client_config)
        assert client.connect()
        time.sleep(0.1)

        # Send data
        test_data = b"UDP test"
        client.send(test_data)
        time.sleep(0.2)

        # Check statistics
        client_stats = client.get_statistics()
        assert client_stats['packets_sent'] == 1
        assert client_stats['bytes_sent'] == len(test_data)

        server_stats = server.get_statistics()
        assert server_stats['packets_received'] == 1
        assert server_stats['bytes_received'] == len(test_data)

        # Cleanup
        client.disconnect()
        server.disconnect()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
