import zstandard as zstd
import io

# 1 MB decompression chunks.  The default is 128 KB, which means the kernel
# is called ~8× more often for the same data volume.  Larger chunks also let
# zstd's window-based back-references span further, improving the compression
# ratio on decompression.
_READ_SIZE = 1 << 20   # 1 MB


def open_zst_stream(file_path, read_size: int = _READ_SIZE):

    fh     = open(file_path, "rb")
    dctx   = zstd.ZstdDecompressor(max_window_size=2**31)
    stream = dctx.stream_reader(fh, read_size=read_size)

    return io.TextIOWrapper(stream, encoding="utf-8", errors="replace")
