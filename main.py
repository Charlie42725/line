# lines 160–end
import time, ctypes, queue, threading
from utils.constants import PROCESS_QUERY_INFORMATION, PROCESS_VM_READ, MEM_COMMIT, PAGE_READWRITE, SYSTEM_INFO, MEMORY_BASIC_INFORMATION, k32
from utils.utils import find_pid
from core.json_scanner import scan_chunk_for_json

from hooks.frida_hook import FridaHookManager
from script.hooked_script import HOOK_SCRIPT
from utils.utils import event_consumer

def main():
    pid = find_pid("LINE.exe")
    hProc = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    sys_info = SYSTEM_INFO(); k32.GetSystemInfo(ctypes.byref(sys_info))
    lo = ctypes.cast(sys_info.lpMinimumApplicationAddress, ctypes.c_void_p).value
    hi = ctypes.cast(sys_info.lpMaximumApplicationAddress, ctypes.c_void_p).value
    interval = 2
    mbi = MEMORY_BASIC_INFORMATION()

    event_bus = queue.Queue()
    hook_manager = FridaHookManager(pid, event_bus)
    hook_manager.start_hook(HOOK_SCRIPT)

    threading.Thread(target=event_consumer, args=(event_bus,), daemon=True).start()

    try:
        while True:
            addr = lo
            while addr < hi:
                if k32.VirtualQueryEx(hProc, ctypes.c_void_p(addr),
                                      ctypes.byref(mbi), ctypes.sizeof(mbi)):
                    if (mbi.State & MEM_COMMIT) and (mbi.Protect & PAGE_READWRITE):
                        buf = ctypes.create_string_buffer(mbi.RegionSize)
                        out = ctypes.c_size_t()
                        if k32.ReadProcessMemory(hProc, ctypes.c_void_p(addr),
                                                 buf, mbi.RegionSize, ctypes.byref(out)):

                            chunk = buf.raw[:out.value]
                            scan_chunk_for_json(chunk)

                addr += mbi.RegionSize
            time.sleep(interval)

    finally:
        k32.CloseHandle(hProc)
        hook_manager.stop_hook()

if __name__ == "__main__":
    main()
