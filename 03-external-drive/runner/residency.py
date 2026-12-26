"""Exact resident page counts per model part (macOS page cache), via mincore, without reading the file.

Parts: "table" = per_layer_token_embd, "experts" = tensors with "_exps" in the name, "other" = the rest. A page
that straddles two tensors of different parts is counted in both (at most two pages per tensor).
"""
import ctypes
import mmap
import os

PAGE = os.sysconf('SC_PAGE_SIZE')
_libc = ctypes.CDLL(None, use_errno=True)
_libc.mmap.restype = ctypes.c_void_p
_libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
_libc.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
_libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p]
_MAP_FAILED = ctypes.c_void_p(-1).value
_ranges = {}


def part(name):
    if 'per_layer_token_embd' in name:
        return 'table'
    return 'experts' if '_exps' in name else 'other'


def ranges(path):
    if path not in _ranges:
        import gguf  # only the runner needs it
        r = {'table': [], 'experts': [], 'other': []}
        for t in gguf.GGUFReader(path).tensors:
            r[part(t.name)].append((int(t.data_offset), int(t.n_bytes)))
        _ranges[path] = r
    return _ranges[path]


def residency(path):
    rs_all = ranges(path)
    size = os.path.getsize(path)
    fd = os.open(path, os.O_RDONLY)
    raw = _libc.mmap(None, size, mmap.PROT_READ, mmap.MAP_SHARED, fd, 0)
    if raw in (None, _MAP_FAILED):
        os.close(fd)
        raise OSError(ctypes.get_errno(), 'mmap failed')
    out = {}
    try:
        for name, rs in rs_all.items():
            total = resident = 0
            for off, n in rs:
                start = off - off % PAGE
                length = off + n - start
                pages = (length + PAGE - 1) // PAGE
                vec = ctypes.create_string_buffer(pages)
                if _libc.mincore(ctypes.c_void_p(raw + start), length, vec) != 0:
                    raise OSError(ctypes.get_errno(), 'mincore failed')
                resident += sum(b & 1 for b in vec.raw)
                total += pages
            out[name] = {'pages': total, 'resident_pages': resident, 'page_bytes': PAGE}
    finally:
        _libc.munmap(ctypes.c_void_p(raw), size)
        os.close(fd)
    return out



def prefetch(path, parts=('experts', 'other'), chunk=8 << 20):
    """Read the given parts of the file with ordinary reads, so the OS caches them. The table is never read on
    purpose, but the OS's read-ahead can still cache a little of it (measured: 541 pages, 0.08%). Returns bytes
    read. The runner calls this through the CLI below, as a child process under the memory watchdog."""
    if chunk <= 0:
        raise ValueError('chunk must be positive')
    rs_all = ranges(path)
    fd = os.open(path, os.O_RDONLY)
    done = 0
    try:
        for name in parts:
            for off, n in rs_all[name]:
                end = off + n
                while off < end:
                    got = len(os.pread(fd, min(chunk, end - off), off))
                    if got == 0:
                        raise OSError(f'unexpected end of file at byte {off} of {path}')
                    done += got
                    off += got
    finally:
        os.close(fd)
    return done


if __name__ == '__main__':  # python -I residency.py prefetch <model>
    import json
    import sys
    if len(sys.argv) != 3 or sys.argv[1] != 'prefetch':
        sys.exit('usage: residency.py prefetch <model>')
    print(json.dumps({'bytes': prefetch(sys.argv[2])}))
