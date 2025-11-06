from flask import Flask, jsonify, send_from_directory, request
from pathlib import Path
import os
import sys
import argparse
import socket
import logging

# Load environment variables from .env if available
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)

# Configure JSON responses
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = True
app.config['JSON_SORT_KEYS'] = False


@app.route("/")
def serve_smoke_test():
    """
    Serve the smoke-test HTML file located in the same directory as this script.
    This allows previewing the UI without relying on Flask static folders.
    """
    base_dir = Path(__file__).resolve().parent
    filename = "test_index.html"
    file_path = base_dir / filename
    if not file_path.is_file():
        return (
            f"<h1>Smoke test file not found</h1><p>Expected at: {file_path}</p>",
            404,
            {"Content-Type": "text/html"},
        )
    return send_from_directory(base_dir, filename)


@app.route("/api/health")
def health_check():
    """
    Health check endpoint for automated monitoring.
    Returns a simple JSON indicating the service status.
    """
    return jsonify({"status": "ok"})


def find_free_port():
    """
    Find a free port on localhost by binding to port 0.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def parse_cli_args():
    """
    Parse command line arguments for host and port.
    """
    parser = argparse.ArgumentParser(description="Run the Carpool backend Flask server.")
    parser.add_argument(
        "--host",
        type=str,
        default=None,
        help="Host IP address to listen on (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port number to listen on (default: environment variable or random free port)",
    )
    args, unknown = parser.parse_known_args()
    return args


def get_server_config():
    """
    Determine host and port configuration for the Flask server.
    Priority:
    1. CLI arguments
    2. Environment variables PREVIEW_SERVER_PORT or PORT
    3. Defaults (host=0.0.0.0, port=random free port)
    """
    args = parse_cli_args()

    host = args.host if args.host else "0.0.0.0"

    # Determine port
    if args.port:
        port = args.port
    else:
        env_port = os.getenv("PREVIEW_SERVER_PORT") or os.getenv("PORT")
        if env_port and env_port.isdigit():
            port = int(env_port)
        else:
            port = find_free_port()

    return host, port


def configure_logging():
    """
    Configure logging for the Flask app and server startup.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
    )
    # Suppress overly verbose werkzeug logs except warnings and errors
    logging.getLogger("werkzeug").setLevel(logging.WARNING)


if __name__ == "__main__":
    configure_logging()
    host, port = get_server_config()
    app.logger.info(f"Starting Carpool backend server on {host}:{port}")
    try:
        # Critical: debug=False to avoid multiprocessing semaphore leaks
        app.run(host=host, port=port, debug=False)
    except Exception as e:
        app.logger.error(f"Failed to start server: {e}")
        sys.exit(1)