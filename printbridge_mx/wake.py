"""Signal an actively processing job to ESPHome. No document data or HA token."""
import socket
import threading
import time

status = "Deaktiviert"


def processing(jobs, queue):
    # IPP job-state 5 = processing. Ignore pending-held, canceled and other queues.
    return any(job.get("job-state") == 5 and
               job.get("job-printer-uri", "").endswith("/printers/" + queue)
               for job in jobs.values())


def active(queue):
    import cups
    client = cups.Connection(host="/run/cups/cups.sock")
    return processing(client.getJobs(which_jobs="not-completed",
                      requested_attributes=["job-id", "job-state", "job-printer-uri"]), queue)


def monitor(queue, esp, source):
    global status
    previous = None
    while True:
        try:
            busy = active(queue)
            if busy or busy != previous:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.bind((source, 0))
                    sock.sendto(b"MX1:1" if busy else b"MX1:0", (esp, 9101))
            status = "Auftrag in Bearbeitung · Signal aktiv" if busy else "Bereit · kein aktiver Auftrag"
            if busy != previous:
                print("Einschaltsignal:", status, flush=True)
            previous = busy
        except Exception as exc:
            status = "Signal pausiert · " + type(exc).__name__
            if previous is not None:
                print(status, flush=True)
            previous = None
        time.sleep(2)


def launch(queue, esp, source):
    threading.Thread(target=monitor, args=(queue, esp, source), daemon=True).start()
