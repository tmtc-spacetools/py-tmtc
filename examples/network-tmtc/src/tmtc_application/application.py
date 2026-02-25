"""
Main TMTC Application class that integrates all components.
"""

import logging
from pathlib import Path
from typing import Optional

from tmtc.core import TMTCHandler
from tmtc.interfaces.serial import SerialHandler, SerialConfig
from tmtc.interfaces.can import CANBus
from tmtc_api import create_app, get_service, get_socketio

from .config import TMTCConfig


class TMTCApplication:
    """
    Main TMTC Application that integrates all components.

    This class handles:
    - Component initialization
    - Callback wiring
    - API server management
    - Lifecycle management
    """

    def __init__(self, config: TMTCConfig):
        """
        Initialize TMTC Application.

        Args:
            config: Configuration object
        """
        self.config = config
        self.logger = self._setup_logging()

        # Components
        self.tmtc_handler: Optional[TMTCHandler] = None
        self.serial_handler: Optional[SerialHandler] = None
        self.can_bus: Optional[CANBus] = None
        self.api_service = None
        self.flask_app = None

        # Middleware instances
        self.middleware_instances = []

        # State
        self._running = False

    def _setup_logging(self) -> logging.Logger:
        """
        Set up logging for the application.

        Returns:
            Logger instance
        """
        logger = logging.getLogger('tmtc_application')
        logger.setLevel(getattr(logging, self.config.log_level.upper(), logging.INFO))

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        # File handler (if configured)
        if self.config.log_file:
            file_handler = logging.FileHandler(self.config.log_file)
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

        return logger

    def initialize(self):
        """
        Initialize all components based on configuration.
        """
        self.logger.info("Initializing TMTC Application...")

        # Initialize TMTC Handler
        self._initialize_tmtc_handler()

        # Initialize Serial Handler
        self._initialize_serial_handler()

        # Initialize CAN Bus (if enabled)
        if self.config.can_enabled:
            self._initialize_can_bus()

        # Initialize API Service
        if self.config.api_enabled:
            self._initialize_api()

        # Initialize Middleware
        self._initialize_middleware()

        # Wire components together
        self._wire_components()

        self.logger.info("TMTC Application initialized successfully")

    def _initialize_tmtc_handler(self):
        """Initialize TMTC Handler with protocol."""
        self.logger.info("Initializing TMTC Handler...")

        # Load protocol if specified
        if self.config.protocol_file:
            protocol_path = Path(self.config.protocol_file)
            if protocol_path.exists():
                self.logger.info(f"Loading protocol from: {protocol_path}")
                self.tmtc_handler = TMTCHandler.from_file(str(protocol_path))
                self.logger.info("Protocol loaded successfully")
            else:
                self.logger.warning(f"Protocol file not found: {protocol_path}")
                self.logger.warning("Starting without protocol - limited functionality")
                self.tmtc_handler = None
        else:
            self.logger.info("No protocol file specified - starting without protocol")
            self.tmtc_handler = None

    def _initialize_serial_handler(self):
        """Initialize Serial Handler."""
        self.logger.info("Initializing Serial Handler...")

        # Create serial configuration
        # Use a default port or None if not specified
        port = self.config.serial_port if self.config.serial_port else "/dev/ttyUSB0"

        serial_config = SerialConfig(
            port=port,
            baudrate=self.config.serial_baudrate
        )

        self.serial_handler = SerialHandler(serial_config)
        self.logger.info(f"Serial handler created with port: {port} @ {self.config.serial_baudrate}")

        # Auto-connect if enabled and port is specified
        if self.config.serial_auto_connect and self.config.serial_port:
            self.logger.info("Auto-connecting to serial port...")
            try:
                self.serial_handler.connect()
                self.logger.info("Serial connection established")
            except Exception as e:
                self.logger.error(f"Failed to connect to serial port: {e}")

    def _initialize_can_bus(self):
        """Initialize CAN Bus."""
        self.logger.info("Initializing CAN Bus...")

        if not self.tmtc_handler:
            self.logger.error("Cannot initialize CAN Bus: TMTC Handler not initialized")
            return

        try:
            self.can_bus = CANBus(
                tmtc_handler=self.tmtc_handler,
                rx_message_name=self.config.can_rx_message_name,
                tx_message_name=self.config.can_tx_message_name
            )
            self.logger.info("CAN Bus initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize CAN Bus: {e}")
            self.can_bus = None

    def _initialize_api(self):
        """Initialize REST API."""
        self.logger.info("Initializing REST API...")

        # Get the singleton service
        self.api_service = get_service()

        # Create Flask app
        self.flask_app = create_app()

        self.logger.info(
            f"REST API initialized at http://{self.config.api_host}:{self.config.api_port}"
        )
        self.logger.info(f"Swagger UI available at http://localhost:{self.config.api_port}/api/docs")

    def _initialize_middleware(self):
        """Initialize middleware interfaces (MQTT, Links-and-Nodes, etc.)."""
        middleware_config = self.config.middleware_config

        if not middleware_config:
            self.logger.info("No middleware configured")
            return

        self.logger.info("Initializing middleware interfaces...")

        # MQTT Middleware
        if middleware_config.get('mqtt', {}).get('enabled', False):
            try:
                from mqtt_interface import MQTTMiddleware, MQTTConfig
                mqtt_config = MQTTConfig.from_dict(middleware_config['mqtt'])
                mqtt_middleware = MQTTMiddleware(mqtt_config)

                if mqtt_middleware.start():
                    self.middleware_instances.append(mqtt_middleware)
                    self.logger.info("✓ MQTT middleware initialized and started")
                else:
                    self.logger.error("✗ Failed to start MQTT middleware")
            except ImportError:
                self.logger.warning("mqtt-interface not installed - skipping MQTT middleware")
            except Exception as e:
                self.logger.error(f"Error initializing MQTT middleware: {e}")

        # Links-and-Nodes Middleware
        if middleware_config.get('links_and_nodes', {}).get('enabled', False):
            try:
                from ln_interface import LNMiddleware, LNConfig
                ln_config = LNConfig.from_dict(middleware_config['links_and_nodes'])
                ln_middleware = LNMiddleware(ln_config)

                if ln_middleware.start():
                    self.middleware_instances.append(ln_middleware)
                    self.logger.info("✓ Links-and-Nodes middleware initialized and started")
                else:
                    self.logger.error("✗ Failed to start Links-and-Nodes middleware")
            except ImportError:
                self.logger.warning("ln-interface not installed or links_and_nodes library missing - skipping LN middleware")
            except Exception as e:
                self.logger.error(f"Error initializing Links-and-Nodes middleware: {e}")

        if self.middleware_instances:
            self.logger.info(f"Middleware initialized: {len(self.middleware_instances)} interface(s) active")
        else:
            self.logger.info("No middleware interfaces active")

    def _wire_components(self):
        """Wire components together with callbacks."""
        self.logger.info("Wiring components...")

        # Set components in API service
        if self.api_service:
            self.api_service.set_components(
                protocol_handler=self.tmtc_handler,
                serial_handler=self.serial_handler,
                can_bus=self.can_bus
            )
            self.logger.debug("Components registered with API service")

        # Wire serial data to WebSocket streamer for real-time streaming
        if self.serial_handler:
            try:
                from websocket_interface.streaming import get_streamer
                streamer = get_streamer()
                self.logger.info(f"Got streamer: {streamer}")
                if streamer:
                    def on_serial_data(data: bytes):
                        """Stream raw serial data to WebSocket clients."""
                        self.logger.debug(f"Serial callback received {len(data)} bytes")
                        streamer.stream_raw_data(data)

                    self.serial_handler.add_data_callback(on_serial_data)
                    self.logger.info("Serial data wired to WebSocket streamer")
                else:
                    self.logger.warning("Streamer is None - WebSocket not initialized yet")
            except ImportError as e:
                self.logger.warning(f"websocket_interface not available: {e}")

            # Start async reading if connected
            if self.serial_handler.is_connected():
                self.serial_handler.start_async_read()
                self.logger.info("Serial async reading started")

        # Wire middleware
        self._wire_middleware()

        self.logger.info("Component wiring complete")

    def _wire_middleware(self):
        """Wire middleware instances to TMTC handler."""
        if not self.middleware_instances:
            return

        if not self.tmtc_handler:
            self.logger.warning("Cannot wire middleware: TMTC handler not initialized")
            return

        self.logger.info("Wiring middleware interfaces...")

        for middleware in self.middleware_instances:
            middleware_name = middleware.__class__.__name__

            try:
                # Wire TM messages: TMTC decoder -> Middleware publisher
                # Get TM decoder and add callback to publish to middleware
                tm_decoder = self.tmtc_handler.get_tm_decoder()
                if tm_decoder:
                    def create_tm_callback(mw):
                        """Create TM callback closure for specific middleware."""
                        def on_tm_message(message):
                            """Callback when TM message decoded."""
                            try:
                                mw.publish_tm_message(message)
                            except Exception as e:
                                self.logger.error(f"Error publishing TM to {mw.__class__.__name__}: {e}")
                        return on_tm_message

                    tm_decoder.add_message_callback(create_tm_callback(middleware))
                    self.logger.info(f"  ✓ {middleware_name}: TM messages wired (decoder -> middleware)")

                # Wire TC commands: Middleware subscriber -> TC encoder -> Serial
                # Subscribe to all TC message types and encode them for serial
                if self.serial_handler:
                    tc_encoder = self.tmtc_handler.get_tc_encoder()
                    if tc_encoder:
                        # Get list of TC message names from protocol
                        tc_message_names = self.tmtc_handler.get_tc_message_names() if hasattr(
                            self.tmtc_handler, 'get_tc_message_names'
                        ) else []

                        if tc_message_names:
                            for msg_name in tc_message_names:
                                def create_tc_callback(encoder, serial, msg_type):
                                    """Create TC callback closure for specific message type."""
                                    def on_tc_command(message_name, fields):
                                        """Callback when TC command received from middleware."""
                                        try:
                                            self.logger.info(f"TC command '{msg_type}' received from middleware")
                                            # Encode TC message
                                            encoded = encoder.encode_message(msg_type, fields)
                                            if encoded:
                                                # Send to serial
                                                serial.write(encoded)
                                                self.logger.debug(f"TC command '{msg_type}' sent to serial")
                                            else:
                                                self.logger.error(f"Failed to encode TC message '{msg_type}'")
                                        except Exception as e:
                                            self.logger.error(f"Error handling TC command '{msg_type}': {e}")
                                    return on_tc_command

                                middleware.subscribe_to_tc(
                                    msg_name,
                                    create_tc_callback(tc_encoder, self.serial_handler, msg_name)
                                )

                            self.logger.info(f"  ✓ {middleware_name}: TC commands wired (middleware -> encoder -> serial)")
                        else:
                            self.logger.warning(f"  ⚠ {middleware_name}: No TC messages in protocol - TC wiring skipped")
                else:
                    self.logger.warning(f"  ⚠ {middleware_name}: Serial handler not available - TC wiring skipped")

            except Exception as e:
                self.logger.error(f"Error wiring {middleware_name}: {e}")

        self.logger.info(f"Middleware wiring complete: {len(self.middleware_instances)} interface(s) wired")

    def start_api(self, blocking: bool = True):
        """
        Start the REST API server with WebSocket support.

        Args:
            blocking: If True, blocks until server stops. If False, returns immediately.
        """
        if not self.flask_app:
            self.logger.error("Cannot start API: Flask app not initialized")
            return

        self.logger.info(f"Starting API server on {self.config.api_host}:{self.config.api_port}...")

        self._running = True

        try:
            # Use SocketIO to run the server (enables WebSocket support)
            socketio = get_socketio()
            if socketio:
                self.logger.info("Starting with WebSocket support enabled")
                socketio.run(
                    self.flask_app,
                    host=self.config.api_host,
                    port=self.config.api_port,
                    debug=self.config.api_debug,
                    use_reloader=False,
                    allow_unsafe_werkzeug=True
                )
            else:
                # Fallback to regular Flask if SocketIO not available
                self.logger.warning("SocketIO not available, starting without WebSocket support")
                self.flask_app.run(
                    host=self.config.api_host,
                    port=self.config.api_port,
                    debug=self.config.api_debug,
                    use_reloader=False
                )
        except KeyboardInterrupt:
            self.logger.info("API server stopped by user")
        except Exception as e:
            self.logger.error(f"API server error: {e}")
        finally:
            self._running = False

    def stop(self):
        """Stop the application and clean up resources."""
        self.logger.info("Stopping TMTC Application...")

        # Stop middleware instances
        if self.middleware_instances:
            self.logger.info("Stopping middleware interfaces...")
            for middleware in self.middleware_instances:
                try:
                    middleware.stop()
                    self.logger.info(f"  ✓ {middleware.__class__.__name__} stopped")
                except Exception as e:
                    self.logger.error(f"Error stopping {middleware.__class__.__name__}: {e}")
            self.middleware_instances.clear()

        # Disconnect serial
        if self.serial_handler and self.serial_handler.is_connected():
            self.logger.info("Disconnecting serial port...")
            self.serial_handler.disconnect()

        self._running = False
        self.logger.info("TMTC Application stopped")

    def run_console(self):
        """
        Run in console mode for interactive testing.
        """
        self.logger.info("Starting console mode...")
        self.logger.info("Commands:")
        self.logger.info("  status - Show component status")
        self.logger.info("  connect - Connect to serial port")
        self.logger.info("  disconnect - Disconnect from serial port")
        self.logger.info("  quit - Exit application")

        while True:
            try:
                cmd = input("\ntmtc> ").strip().lower()

                if cmd == 'quit' or cmd == 'exit':
                    break
                elif cmd == 'status':
                    self._print_status()
                elif cmd == 'connect':
                    if self.serial_handler:
                        self.serial_handler.connect()
                        self.logger.info("Connected to serial port")
                    else:
                        self.logger.error("Serial handler not initialized")
                elif cmd == 'disconnect':
                    if self.serial_handler:
                        self.serial_handler.disconnect()
                        self.logger.info("Disconnected from serial port")
                    else:
                        self.logger.error("Serial handler not initialized")
                elif cmd == 'help':
                    self.logger.info("Available commands: status, connect, disconnect, quit")
                elif cmd:
                    self.logger.warning(f"Unknown command: {cmd}")

            except KeyboardInterrupt:
                self.logger.info("\nExiting...")
                break
            except Exception as e:
                self.logger.error(f"Error: {e}")

        self.stop()

    def _print_status(self):
        """Print status of all components."""
        print("\n=== TMTC Application Status ===")
        print(f"TMTC Handler: {'✓' if self.tmtc_handler else '✗'}")
        print(f"Serial Handler: {'✓' if self.serial_handler else '✗'}")
        if self.serial_handler:
            print(f"  Connected: {'✓' if self.serial_handler.is_connected() else '✗'}")
            if self.config.serial_port:
                print(f"  Port: {self.config.serial_port}")
                print(f"  Baudrate: {self.config.serial_baudrate}")
        print(f"CAN Bus: {'✓ (enabled)' if self.can_bus else '✗ (disabled)'}")
        print(f"API Server: {'✓ (enabled)' if self.flask_app else '✗ (disabled)'}")
        if self.flask_app:
            print(f"  URL: http://localhost:{self.config.api_port}")

        # Middleware status
        if self.middleware_instances:
            print(f"Middleware: ✓ ({len(self.middleware_instances)} active)")
            for mw in self.middleware_instances:
                mw_name = mw.__class__.__name__
                stats = mw.get_statistics()
                print(f"  {mw_name}:")
                print(f"    Running: {'✓' if stats.get('running', False) else '✗'}")
                if 'messages_published' in stats:
                    print(f"    Published: {stats['messages_published']}")
                if 'messages_received' in stats:
                    print(f"    Received: {stats['messages_received']}")
        else:
            print(f"Middleware: ✗ (disabled)")

        print("=" * 35)

    @property
    def is_running(self) -> bool:
        """Check if application is running."""
        return self._running
