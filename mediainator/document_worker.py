"""Isolated worker for a single document job (including malformed input)."""
import json,sys,os,signal
from .document_core import process_job

def main():
    # Linux: stop the worker if a forced module close kills its parent.
    if sys.platform.startswith('linux'):
        import ctypes
        parent=os.getppid()
        def stop(*_):raise SystemExit(1)
        signal.signal(signal.SIGTERM,stop)
        if ctypes.CDLL(None).prctl(1,signal.SIGTERM,0,0,0)!=0:raise RuntimeError('Cannot establish worker lifecycle guard.')
        if os.getppid()!=parent or parent==1:return 1
    try:
        request=json.load(sys.stdin)
        print(json.dumps(process_job(request['id'],request['spec'])))
    except Exception as exc:
        print(str(exc),file=sys.stderr);return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
