#!/usr/bin/env python3
"""
Native messaging host for browser integration.

Chrome/Firefox spawn this as a short-lived stdio process per message.
It has no access to a running SpeedDL window, so its only job is to
validate the request and hand it off through the shared intake queue
(see browser/intake.py) for the GUI to pick up, launching the GUI
first if it isn't already running.
"""
import sys
import json
import struct

from .intake import submit_ticket, launch_app_if_needed


def send_message(message):
    """Send a message to the browser"""
    encoded_content = json.dumps(message).encode('utf-8')
    encoded_length = struct.pack('I', len(encoded_content))
    sys.stdout.buffer.write(encoded_length)
    sys.stdout.buffer.write(encoded_content)
    sys.stdout.buffer.flush()


def read_message():
    """Read a single message from the browser, or None at EOF"""
    raw_length = sys.stdin.buffer.read(4)
    if len(raw_length) == 0:
        return None

    message_length = struct.unpack('I', raw_length)[0]
    message = sys.stdin.buffer.read(message_length).decode('utf-8')
    return json.loads(message)


def handle_download(message: dict) -> dict:
    """Validate a download request and queue it for the running GUI"""
    url = message.get('url')

    if not url:
        return {'success': False, 'error': 'No URL provided'}

    if not url.startswith(('http://', 'https://', 'ftp://')):
        return {'success': False, 'error': 'Unsupported URL scheme'}

    ticket_id = submit_ticket(
        url=url,
        filename=message.get('filename'),
        referrer=message.get('referrer'),
        user_agent=message.get('userAgent'),
    )

    launch_app_if_needed()

    return {
        'success': True,
        'message': 'Download queued in SpeedDL',
        'ticket_id': ticket_id,
    }


def main():
    """Main entry point for the native messaging host (sync, one process per call)"""
    try:
        while True:
            message = read_message()
            if message is None:
                break

            if message.get('type') == 'download':
                response = handle_download(message)
            else:
                response = {'success': False, 'error': 'Unknown message type'}

            send_message(response)
    except Exception as e:
        try:
            send_message({'success': False, 'error': str(e)})
        except Exception:
            pass
        sys.exit(1)


if __name__ == '__main__':
    main()
