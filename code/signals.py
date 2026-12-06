
import os
import signal
import sys


# Ensemble des PID lancés en arrière-plan
background_pids = set()

# Indique qu'un signal SIGCHLD a été reçu
sigchld_received = False
background_completions = []
background_errors = []
sigchld_callback = None


def register_background_pid(pid):
    if pid is not None:
        background_pids.add(pid)
        if sigchld_received:
            _collect_background_processes()


def register_background_pids(pids):
    for pid in pids:
        register_background_pid(pid)


def handle_sigchld(signum, frame):
    """Collecte les enfants terminés et notifie le shell si nécessaire."""
    global sigchld_received
    sigchld_received = True
    _collect_background_processes()
    if sigchld_callback is not None:
        sigchld_callback()


def _collect_background_processes():

    for pid in list(background_pids):

        try:

            result = os.waitpid(
                pid,
                os.WNOHANG
            )

            # Le processus fonctionne encore
            if result[0] == 0:
                continue

            status = os.waitstatus_to_exitcode(
                result[1]
            )

            background_pids.discard(pid)
            background_completions.append((pid, status))

        except ChildProcessError:

            background_pids.discard(pid)

        except InterruptedError:

            continue

        except OSError as error:

            background_errors.append((pid, str(error)))
            background_pids.discard(pid)


def reap_background_processes():
    """Affiche les résultats que le gestionnaire SIGCHLD a récupérés."""

    global sigchld_received

    sigchld_received = False
    completions = list(background_completions)
    errors = list(background_errors)
    background_completions.clear()
    background_errors.clear()

    for pid, status in completions:
        print(
            f"\n[OPSH] Processus {pid} terminé "
            f"(code : {status})."
        )

    for pid, error in errors:
        print(
            f"\n[OPSH] Erreur de récupération du PID "
            f"{pid} : {error}",
            file=sys.stderr
        )

    return len(completions) + len(errors)


def setup_signals(on_sigchld=None):
    """
    Configure les signaux du shell principal.
    """
    global sigchld_callback
    sigchld_callback = on_sigchld

    # SIGCHLD : notification de fin/changement d'état d'un enfant
    signal.signal(
        signal.SIGCHLD,
        handle_sigchld
    )

    # Le shell parent ignore Ctrl+C.
    # Les processus enfants rétablissent SIGINT par défaut
    # dans executor.py.
    signal.signal(
        signal.SIGINT,
        signal.SIG_IGN
    )
