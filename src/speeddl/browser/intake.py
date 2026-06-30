"""
Bridge between the browser extension's native messaging host and a
running SpeedDL instance.

The native host process Chrome/Firefox launches is short-lived and has
no direct handle to the GUI, so it cannot hand off a download in
memory. Instead it drops a small JSON "ticket" file into a shared
intake directory, and the running MainWindow polls that directory and
turns each ticket into a real queued download. If SpeedDL isn't
running yet, the native host starts it so the ticket still gets
picked up.
"""
import json
import os
import sys
import time
import uuid
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

import appdirs


def intake_dir() -> Path:
    """Directory where pending browser-captured downloads are staged"""
    directory = Path(appdirs.user_data_dir("speeddl", "speeddl")) / "incoming"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def pid_file() -> Path:
    """File holding the PID of the currently running SpeedDL GUI, if any"""
    return Path(appdirs.user_data_dir("speeddl", "speeddl")) / "speeddl.pid"


def is_app_running() -> bool:
    """Best-effort check for whether a SpeedDL GUI instance is alive"""
    pf = pid_file()
    if not pf.exists():
        return False

    try:
        pid = int(pf.read_text().strip())
    except (ValueError, OSError):
        return False

    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def write_pid_file():
    """Record the current process as the running SpeedDL instance"""
    try:
        pid_file().write_text(str(os.getpid()))
    except OSError:
        pass


def clear_pid_file():
    """Remove the PID marker on clean shutdown"""
    try:
        pid_file().unlink(missing_ok=True)
    except OSError:
        pass


def submit_ticket(url: str, filename: Optional[str] = None,
                   referrer: Optional[str] = None,
                   user_agent: Optional[str] = None) -> str:
    """Write a pending-download ticket for the running GUI to pick up"""
    ticket_id = uuid.uuid4().hex
    ticket = {
        "id": ticket_id,
        "url": url,
        "filename": filename,
        "referrer": referrer,
        "user_agent": user_agent,
        "created_at": time.time(),
    }

    target = intake_dir() / f"{ticket_id}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ticket))
    tmp.rename(target)  # atomic on POSIX, avoids the GUI reading a half-written file
    return ticket_id


def read_pending_tickets() -> List[Dict]:
    """Read and remove every pending ticket, returning them in creation order"""
    tickets = []
    for path in sorted(intake_dir().glob("*.json")):
        try:
            data = json.loads(path.read_text())
            tickets.append(data)
        except (json.JSONDecodeError, OSError):
            pass
        finally:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
    return tickets


def launch_app_if_needed():
    """Start the SpeedDL GUI in the background if it isn't already running"""
    if is_app_running():
        return

    try:
        subprocess.Popen(
            [sys.executable, "-m", "speeddl.main"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        pass
