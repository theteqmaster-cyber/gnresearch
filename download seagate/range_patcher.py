#!/usr/bin/env python3
"""
Download Seagate — Binary .aria2 Control-File Hole Patcher (Error 8 Rescue).

Some file hosts (e.g. dl.fuckingfast.co) ignore the END byte in HTTP Range headers
(returning 'bytes START-EOF/TOTAL' when asked for 'bytes START-END/TOTAL').
aria2c strictly rejects that with errorCode=8 whenever a multi-split download has
middle gaps left to fill.

This module parses the official aria2 v1 .aria2 binary bitfield, identifies the
exact missing byte slices, downloads ONLY those missing slices using open-ended
'Range: bytes=START-' requests (stopping cleanly at END), writes them directly
into the existing file at the exact byte offsets, updates the .aria2 bitfield
per completed piece for crash-safe resume, and removes the .aria2 file at 100%.
"""

from dataclasses import dataclass
from pathlib import Path
import re
import struct
import time
import urllib.request

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@dataclass
class Aria2ControlInfo:
    ctrl_path: Path
    data_path: Path
    version: int
    extension: int
    info_hash: bytes
    piece_length: int
    total_length: int
    upload_length: int
    bitfield: bytearray
    num_pieces: int
    missing_pieces: list[int]
    missing_ranges: list[tuple[int, int]]  # inclusive (start_byte, end_byte)

    @property
    def missing_bytes(self) -> int:
        return sum(b - a + 1 for a, b in self.missing_ranges)

    @property
    def completed_bytes(self) -> int:
        return max(0, self.total_length - self.missing_bytes)


def _coalesce_pieces(pieces: list[int], piece_length: int, total_length: int) -> list[tuple[int, int]]:
    if not pieces:
        return []
    ranges = []
    s = e = pieces[0]
    for idx in pieces[1:]:
        if idx == e + 1:
            e = idx
        else:
            ranges.append((s * piece_length, min((e + 1) * piece_length, total_length) - 1))
            s = e = idx
    ranges.append((s * piece_length, min((e + 1) * piece_length, total_length) - 1))
    return ranges


def parse_aria2_control(ctrl_path: Path) -> Aria2ControlInfo:
    raw = ctrl_path.read_bytes()
    if len(raw) < 34:
        raise ValueError(f"Control file too small or empty: {ctrl_path.name}")
    ver, ext, ih_len = struct.unpack(">HII", raw[:10])
    if ver != 1:
        raise ValueError(f"Unsupported .aria2 control version {ver}")
    pos = 10
    info_hash = raw[pos:pos + ih_len]
    pos += ih_len
    piece_len, total_len, upload_len, bf_len = struct.unpack(">IQQI", raw[pos:pos + 24])
    pos += 24
    bf = bytearray(raw[pos:pos + bf_len])
    num_pieces = (total_len + piece_len - 1) // piece_len

    missing = []
    for idx in range(num_pieces):
        byte_i = idx // 8
        bit_i = 7 - (idx % 8)
        if byte_i >= len(bf) or not (bf[byte_i] & (1 << bit_i)):
            missing.append(idx)

    data_path = ctrl_path.with_name(ctrl_path.name[:-6]) if ctrl_path.name.endswith(".aria2") else ctrl_path
    return Aria2ControlInfo(
        ctrl_path=ctrl_path,
        data_path=data_path,
        version=ver,
        extension=ext,
        info_hash=info_hash,
        piece_length=piece_len,
        total_length=total_len,
        upload_length=upload_len,
        bitfield=bf,
        num_pieces=num_pieces,
        missing_pieces=missing,
        missing_ranges=_coalesce_pieces(missing, piece_len, total_len),
    )


def save_aria2_control(info: Aria2ControlInfo):
    """Write updated clean aria2 v1 control file with zero in-flight partial chunks."""
    header = struct.pack(">HII", info.version, info.extension, len(info.info_hash))
    meta = struct.pack(">IQQI", info.piece_length, info.total_length, info.upload_length, len(info.bitfield))
    tail = struct.pack(">I", 0)  # 0 in-flight pieces (all completed pieces marked in bitfield)
    tmp = info.ctrl_path.with_suffix(".aria2.tmp")
    tmp.write_bytes(header + info.info_hash + meta + bytes(info.bitfield) + tail)
    tmp.replace(info.ctrl_path)


def _mark_piece_done(info: Aria2ControlInfo, piece_idx: int):
    byte_i = piece_idx // 8
    bit_i = 7 - (piece_idx % 8)
    info.bitfield[byte_i] |= (1 << bit_i)


def patch_missing_slices(
    data_path: Path,
    url: str,
    progress_cb=None,
    stop_event=None,
    max_retries: int = 8,
) -> dict:
    """
    Download ONLY the missing slices of `data_path` using open-ended 'Range: bytes=START-'
    requests, preserving every byte already downloaded on disk.
    """
    ctrl_path = Path(str(data_path) + ".aria2")
    if not ctrl_path.exists():
        if data_path.exists() and data_path.stat().st_size > 0:
            return {"ok": True, "already_complete": True, "bytes_fetched": 0, "total": data_path.stat().st_size}
        raise FileNotFoundError(f"Missing control file: {ctrl_path}")

    info = parse_aria2_control(ctrl_path)
    if not info.missing_pieces:
        ctrl_path.unlink(missing_ok=True)
        return {"ok": True, "already_complete": True, "bytes_fetched": 0, "total": info.total_length}

    if not data_path.exists():
        raise FileNotFoundError(f"Target data file missing: {data_path}")

    bytes_fetched_session = 0
    attempt = 0

    with data_path.open("r+b") as fh:
        # Ensure file is at exact total_length
        fh.seek(0, 2)
        if fh.tell() < info.total_length:
            fh.truncate(info.total_length)

        while True:
            if stop_event and stop_event.is_set():
                save_aria2_control(info)
                return {"ok": False, "cancelled": True, "bytes_fetched": bytes_fetched_session, "total": info.total_length}

            # Recompute remaining missing pieces & contiguous ranges
            missing = []
            for idx in range(info.num_pieces):
                if not (info.bitfield[idx // 8] & (1 << (7 - (idx % 8)))):
                    missing.append(idx)
            if not missing:
                break

            ranges = _coalesce_pieces(missing, info.piece_length, info.total_length)
            start_b, end_b = ranges[0]
            need_bytes = end_b - start_b + 1

            try:
                req = urllib.request.Request(
                    url.strip(),
                    headers={
                        "User-Agent": BROWSER_UA,
                        "Accept": "*/*",
                        "Range": f"bytes={start_b}-",
                    },
                    method="GET",
                )
                with urllib.request.urlopen(req, timeout=25) as resp:
                    if resp.status != 206:
                        raise RuntimeError(f"Server returned HTTP {resp.status} instead of 206 Partial Content")
                    cr = resp.headers.get("Content-Range", "")
                    m_cr = re.match(r"bytes\s+(\d+)-(\d+)/(\d+)", cr.strip(), re.IGNORECASE)
                    if not m_cr:
                        raise RuntimeError(f"Unexpected Content-Range: {cr}")
                    r_start, _r_end, r_total = int(m_cr.group(1)), int(m_cr.group(2)), int(m_cr.group(3))
                    if r_start != start_b or r_total != info.total_length:
                        raise RuntimeError(
                            f"Range mismatch: got start={r_start} total={r_total}, expected start={start_b} total={info.total_length}"
                        )

                    attempt = 0  # reset retry counter on successful stream open
                    cur_pos = start_b
                    fh.seek(cur_pos)
                    t_last = time.monotonic()
                    bytes_since_tick = 0
                    piece_end = ((cur_pos // info.piece_length) + 1) * info.piece_length
                    last_saved_piece = -1

                    while cur_pos <= end_b:
                        if stop_event and stop_event.is_set():
                            fh.flush()
                            save_aria2_control(info)
                            return {"ok": False, "cancelled": True, "bytes_fetched": bytes_fetched_session, "total": info.total_length}

                        to_read = min(262_144, end_b - cur_pos + 1)
                        chunk = resp.read(to_read)
                        if not chunk:
                            raise ConnectionError("Stream closed early before slice completed")

                        fh.write(chunk)
                        n = len(chunk)
                        cur_pos += n
                        bytes_fetched_session += n
                        bytes_since_tick += n

                        # Mark every fully completed piece in bitfield
                        while cur_pos >= min(piece_end, info.total_length):
                            done_piece = (piece_end // info.piece_length) - 1
                            if 0 <= done_piece < info.num_pieces:
                                _mark_piece_done(info, done_piece)
                                last_saved_piece = done_piece
                            piece_end += info.piece_length

                        now = time.monotonic()
                        if now - t_last >= 0.75:
                            dt = now - t_last
                            spd = int(bytes_since_tick / dt)
                            fh.flush()
                            if last_saved_piece >= 0:
                                save_aria2_control(info)
                                last_saved_piece = -1
                            done_cnt = sum(bin(b).count("1") for b in info.bitfield)
                            comp_b = min(info.total_length, done_cnt * info.piece_length)
                            if progress_cb:
                                progress_cb(comp_b, info.total_length, spd)
                            t_last = now
                            bytes_since_tick = 0

                    fh.flush()
                    save_aria2_control(info)
            except Exception as e:
                attempt += 1
                fh.flush()
                save_aria2_control(info)
                if attempt > max_retries:
                    raise RuntimeError(f"Hole patch failed after {max_retries} retries: {e}") from e
                time.sleep(min(6, attempt * 1.5))

    # Final verification: confirm all pieces done & exact file size!
    for idx in range(info.num_pieces):
        if not (info.bitfield[idx // 8] & (1 << (7 - (idx % 8)))):
            raise RuntimeError(f"Piece {idx} still incomplete after patch!")
    if data_path.stat().st_size != info.total_length:
        raise RuntimeError(f"Size mismatch: {data_path.stat().st_size} != {info.total_length}")

    ctrl_path.unlink(missing_ok=True)
    if progress_cb:
        progress_cb(info.total_length, info.total_length, 0)
    return {
        "ok": True,
        "already_complete": False,
        "bytes_fetched": bytes_fetched_session,
        "total": info.total_length,
    }

