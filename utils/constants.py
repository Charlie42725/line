# lines 1–35
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
scan_utf8_memory_v2.py ― 讀 Process Memory，抓 LINE JSON + 中英混合字串
"""

import ctypes, re, time
from ctypes import wintypes


# —————— Win32 常量 / 結構 / 原型 ——————
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ          = 0x0010
MEM_COMMIT               = 0x1000
PAGE_READWRITE           = 0x04
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

class SYSTEM_INFO(ctypes.Structure):
    _fields_ = [("wProcessorArchitecture", wintypes.WORD),
                ("wReserved",              wintypes.WORD),
                ("dwPageSize",             wintypes.DWORD),
                ("lpMinimumApplicationAddress", wintypes.LPVOID),
                ("lpMaximumApplicationAddress", wintypes.LPVOID),
                ("dwActiveProcessorMask",  wintypes.LPVOID),
                ("dwNumberOfProcessors",   wintypes.DWORD),
                ("dwProcessorType",        wintypes.DWORD),
                ("dwAllocationGranularity",wintypes.DWORD),
                ("wProcessorLevel",        wintypes.WORD),
                ("wProcessorRevision",     wintypes.WORD)]

class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [("BaseAddress",       wintypes.LPVOID),
                ("AllocationBase",    wintypes.LPVOID),
                ("AllocationProtect", wintypes.DWORD),
                ("RegionSize",        ctypes.c_size_t),
                ("State",             wintypes.DWORD),
                ("Protect",           wintypes.DWORD),
                ("Type",              wintypes.DWORD)]

# --- WinAPI prototypes
k32.OpenProcess.argtypes       = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.OpenProcess.restype        = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, wintypes.LPCVOID,
                                  wintypes.LPVOID, ctypes.c_size_t,
                                  ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.restype  = wintypes.BOOL
k32.VirtualQueryEx.argtypes    = [wintypes.HANDLE, wintypes.LPCVOID,
                                  ctypes.POINTER(MEMORY_BASIC_INFORMATION),
                                  ctypes.c_size_t]
k32.VirtualQueryEx.restype     = ctypes.c_size_t
k32.GetSystemInfo.argtypes     = [ctypes.POINTER(SYSTEM_INFO)]

# 抓取完整的 JSON 物件（用大括號配對）
JSON_RE = re.compile(rb'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', re.DOTALL)
REQUIRED_FIELDS = ["chatId", "type"]


Now = int(time.time()*1000)