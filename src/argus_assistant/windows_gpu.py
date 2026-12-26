"""Read-only Windows DXGI 1.1 adapter inventory (no driver or compute changes)."""
from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Adapter:
    name: str
    vendor_id: int
    dedicated_bytes: int
    shared_bytes: int
    flags: int

def hardware_adapters(rows):
    """Exclude software and remote adapters from local hardware recommendations."""
    return tuple(row for row in rows if row.name.strip() and not row.flags & 3
                 and row.dedicated_bytes >= 0 and row.shared_bytes >= 0)

def enumerate_adapters():
    if os.name != "nt":
        return ()
    import ctypes as c
    from uuid import UUID
    from ctypes import wintypes as w

    class LUID(c.Structure):
        _fields_=[("LowPart",w.DWORD),("HighPart",w.LONG)]
    class DESC(c.Structure):
        _fields_=[("Description",w.WCHAR*128),("VendorId",w.UINT),("DeviceId",w.UINT),
                  ("SubSysId",w.UINT),("Revision",w.UINT),("DedicatedVideoMemory",c.c_size_t),
                  ("DedicatedSystemMemory",c.c_size_t),("SharedSystemMemory",c.c_size_t),
                  ("AdapterLuid",LUID),("Flags",w.UINT)]

    def method(obj,index,result,*args):
        vtable=c.cast(obj,c.POINTER(c.POINTER(c.c_void_p))).contents
        return c.WINFUNCTYPE(result,c.c_void_p,*args)(vtable[index])

    def release(obj):
        if obj.value:
            method(obj,2,w.ULONG)(obj)

    # IID_IDXGIFactory1, documented DXGI 1.1 interface.
    iid=(c.c_ubyte*16).from_buffer_copy(UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le)
    dll=c.WinDLL("dxgi.dll")
    create=dll.CreateDXGIFactory1
    create.argtypes=[c.c_void_p,c.POINTER(c.c_void_p)]
    create.restype=w.LONG
    factory=c.c_void_p()
    hr=create(c.byref(iid),c.byref(factory))
    if hr<0 or not factory.value:
        return ()
    rows=[]
    try:
        enum=method(factory,12,w.LONG,w.UINT,c.POINTER(c.c_void_p))
        for index in range(64):
            adapter=c.c_void_p()
            hr=enum(factory,index,c.byref(adapter))
            if hr<0 or not adapter.value:
                break
            try:
                desc=DESC()
                if method(adapter,10,w.LONG,c.POINTER(DESC))(adapter,c.byref(desc))>=0:
                    rows.append(Adapter(desc.Description,int(desc.VendorId),
                                        int(desc.DedicatedVideoMemory),int(desc.SharedSystemMemory),int(desc.Flags)))
            finally:
                release(adapter)
    finally:
        release(factory)
    return hardware_adapters(rows)
