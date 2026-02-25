"""
Command-line interface for TMTC Application.
"""

import argparse
import sys
import logging
from pathlib import Path

from .application import TMTCApplication
from .config import load_config, get_default_config
import yaml


def create_default_config(output_path: str):
    """
    Create a default configuration file.

    Args:
        output_path: Path where to save the config file
    """
    config = get_default_config()

    with open(output_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    print(f"Default configuration created at: {output_path}")
    print("Edit this file and run: tmtc-app --config config.yaml")


def main():
    """
    Main entry point for tmtc-app CLI.
    """
    parser = argparse.ArgumentParser(
        description='TMTC Application - Integrated TM/TC System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create default config
  tmtc-app --create-config config.yaml

  # Run with API server
  tmtc-app --config config.yaml

  # Run in console mode
  tmtc-app --config config.yaml --console

  # Run with custom log level
  tmtc-app --config config.yaml --log-level DEBUG
        """
    )

    parser.add_argument(
        '--config',
        type=str,
        help='Path to YAML configuration file'
    )

    parser.add_argument(
        '--console',
        action='store_true',
        help='Run in console mode (interactive)'
    )

    parser.add_argument(
        '--create-config',
        type=str,
        metavar='PATH',
        help='Create a default configuration file at the specified path'
    )

    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        help='Override log level from config'
    )

    parser.add_argument(
        '--version',
        action='store_true',
        help='Show version and exit'
    )

    args = parser.parse_args()

    # Show version
    if args.version:
        from . import __version__
        print(f"tmtc-application version {__version__}")
        return 0

    # Create default config
    if args.create_config:
        try:
            create_default_config(args.create_config)
            return 0
        except Exception as e:
            print(f"Error creating config: {e}", file=sys.stderr)
            return 1

    # Require config file for normal operation
    if not args.config:
        parser.print_help()
        print("\nError: --config is required (or use --create-config to generate one)", file=sys.stderr)
        return 1

    # Load configuration
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f"Error: Configuration file not found: {args.config}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        return 1

    # Override log level if specified
    if args.log_level:
        config.logging['level'] = args.log_level

    # Create and initialize application
    try:
        app = TMTCApplication(config)
        app.initialize()
    except Exception as e:
        print(f"Error initializing application: {e}", file=sys.stderr)
        logging.exception("Initialization error:")
        return 1

    # Run in appropriate mode
    try:
        if args.console:
            # Console mode
            app.run_console()
        else:
            # API server mode
            if not config.api_enabled:
                print("Error: API is disabled in config, but console mode not requested", file=sys.stderr)
                print("Either enable API in config or use --console flag", file=sys.stderr)
                return 1

            app.start_api(blocking=True)

    except KeyboardInterrupt:
        print("\nShutting down...")
        app.stop()
        return 0
    except Exception as e:
        print(f"Error running application: {e}", file=sys.stderr)
        logging.exception("Runtime error:")
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
