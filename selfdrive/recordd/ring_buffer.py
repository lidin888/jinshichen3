"""
Ring Buffer — circular segment manager for DVR recording.

Maintains up to `max_segments` MP4/H.265 segment files on disk.
When full, the oldest segment is deleted to make room.
On snap trigger, copies the last N segments to a timestamped crash directory.
"""

from __future__ import annotations

import os
import shutil
import time
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class RingBuffer:
  """
  Manages a fixed-length ring of video segment files.

  Directory layout:
    base_dir/
      seg_000.mp4
      seg_001.mp4
      ...
      seg_NNN.mp4
    snap/
      crash_20260315_120000/
        seg_NNN-3.mp4
        seg_NNN-2.mp4
        seg_NNN-1.mp4
        seg_NNN.mp4
  """

  SEG_PREFIX = "seg_"
  SEG_EXT    = ".mp4"

  def __init__(self, base_dir: str | Path, max_segments: int = 30):
    self.base_dir = Path(base_dir)
    self.snap_dir = self.base_dir / "snap"
    self.max_segments = max_segments
    self.base_dir.mkdir(parents=True, exist_ok=True)
    self.snap_dir.mkdir(parents=True, exist_ok=True)

    # Ordered list of current segment paths (oldest first)
    self._segments: list[Path] = self._scan_existing()
    self._seg_counter: int = self._next_counter()
    logger.info("RingBuffer init: base=%s  existing=%d  max=%d",
                self.base_dir, len(self._segments), max_segments)

  # ------------------------------------------------------------------
  def next_path(self) -> Path:
    """Return the path for the next segment to record into."""
    path = self.base_dir / f"{self.SEG_PREFIX}{self._seg_counter:06d}{self.SEG_EXT}"
    self._seg_counter += 1
    return path

  def commit(self, path: Path) -> None:
    """
    Mark a segment as complete and add it to the ring.
    Evicts oldest segment if ring is full.
    """
    if not path.exists():
      logger.warning("RingBuffer.commit: path not found %s", path)
      return
    self._segments.append(path)
    while len(self._segments) > self.max_segments:
      oldest = self._segments.pop(0)
      try:
        oldest.unlink()
        logger.debug("RingBuffer: evicted %s", oldest.name)
      except OSError as e:
        logger.warning("RingBuffer: evict failed %s: %s", oldest.name, e)

  def snap(self, n_segments: int = 4) -> Path | None:
    """
    Copy the last `n_segments` segments to a timestamped snap directory.
    Returns the snap directory path, or None if no segments available.
    """
    if not self._segments:
      logger.warning("RingBuffer.snap: no segments to snap")
      return None

    ts = time.strftime("%Y%m%d_%H%M%S")
    dest = self.snap_dir / f"crash_{ts}"
    dest.mkdir(parents=True, exist_ok=True)

    recent = self._segments[-n_segments:]
    for seg in recent:
      try:
        shutil.copy2(seg, dest / seg.name)
      except OSError as e:
        logger.error("RingBuffer.snap: copy failed %s: %s", seg.name, e)

    logger.info("RingBuffer.snap: %d segments → %s", len(recent), dest)
    return dest

  # ------------------------------------------------------------------
  def _scan_existing(self) -> list[Path]:
    """Scan base_dir for existing segment files, sorted by name (= time order)."""
    segs = sorted(
      self.base_dir.glob(f"{self.SEG_PREFIX}*{self.SEG_EXT}")
    )
    return segs

  def _next_counter(self) -> int:
    if not self._segments:
      return 0
    last = self._segments[-1].stem  # e.g. "seg_000042"
    try:
      return int(last[len(self.SEG_PREFIX):]) + 1
    except ValueError:
      return len(self._segments)
