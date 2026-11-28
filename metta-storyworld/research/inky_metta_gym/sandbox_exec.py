"""Run one MeTTa program from stdin inside a Windows Job Object (512 MiB committed-memory cap).

Prints one JSON line: {"ok": true, "results": [[...], ...]} or {"ok": false, "error": ...}.
Started with `python -I` by metta_gym.sandbox_run, which also enforces the wall-clock timeout and
rejects Python-bridge and module forms before this process starts.
"""
import ctypes
import json
import sys


def cap_memory(limit_bytes: int) -> None:
    if sys.platform != "win32":
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))
        return

    class IO(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("a", "b", "c", "d", "e", "f")]

    class BASIC(ctypes.Structure):
        _fields_ = [("p", ctypes.c_longlong), ("j", ctypes.c_longlong), ("flags", ctypes.c_ulong),
                    ("mn", ctypes.c_size_t), ("mx", ctypes.c_size_t), ("apl", ctypes.c_ulong),
                    ("aff", ctypes.c_size_t), ("pri", ctypes.c_ulong), ("sch", ctypes.c_ulong)]

    class EXT(ctypes.Structure):
        _fields_ = [("basic", BASIC), ("io", IO), ("pml", ctypes.c_size_t), ("jml", ctypes.c_size_t),
                    ("ppm", ctypes.c_size_t), ("pjm", ctypes.c_size_t)]

    k = ctypes.windll.kernel32
    k.CreateJobObjectW.restype = ctypes.c_void_p
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
    k.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    job = k.CreateJobObjectW(None, None)
    info = EXT()
    info.basic.flags = 0x200 | 0x2000  # JOB_MEMORY | KILL_ON_JOB_CLOSE
    info.jml = limit_bytes
    if not k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        raise OSError("SetInformationJobObject failed")
    if not k.AssignProcessToJobObject(job, k.GetCurrentProcess()):
        raise OSError("AssignProcessToJobObject failed")


def main():
    program = sys.stdin.read()
    try:
        cap_memory(512 * 1024 * 1024)
        from hyperon import MeTTa
        res = [[str(a) for a in r] for r in MeTTa().run(program)]
        print(json.dumps({"ok": True, "results": res}))
    except MemoryError:
        print(json.dumps({"ok": False, "error": "memory_cap"}))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": type(exc).__name__}))


if __name__ == "__main__":
    main()
