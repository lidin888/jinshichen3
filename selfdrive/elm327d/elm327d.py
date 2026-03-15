#!/usr/bin/env python3
"""
ELM327 SocketCAN Bridge

Translates ELM327 AT commands and OBD2 PIDs into SocketCAN frames and returns
formatted ELM327 ASCII responses. Used by bluetoothd to expose OBD2 diagnostics
to a mobile app over BLE.

Protocol reference:
  - ELM327 datasheet v1.4b
  - ISO 15765-4 (OBD2 over CAN)
  - SAE J1979 (OBD2 services)
"""

import select
import socket
import struct
import time
import logging

from openpilot.common.params import Params

logger = logging.getLogger(__name__)

# OBD2 CAN addresses (11-bit, ISO 15765-4)
OBD2_FUNCTIONAL_ADDR = 0x7DF   # broadcast to all ECUs
OBD2_ECU_RESPONSE_BASE = 0x7E8  # engine ECU response (0x7E8..0x7EF)
OBD2_RESPONSE_RANGE = range(0x7E8, 0x7F0)

# SocketCAN frame format: can_id (4B), len (1B), flags (1B), pad (2B), data (8B)
CAN_HEADER_FMT = "=IBB2x"
CAN_HEADER_LEN = struct.calcsize(CAN_HEADER_FMT)
CAN_DATA_LEN = 8

CAN_RECV_TIMEOUT_S = 0.3  # seconds to wait for ECU response

# ISO 15765-2 (ISO-TP) frame type nibbles
ISOTP_SF = 0x0  # Single Frame
ISOTP_FF = 0x1  # First Frame
ISOTP_CF = 0x2  # Consecutive Frame
ISOTP_FC = 0x3  # Flow Control (sent by us to allow ECU to continue)
ISOTP_FC_FRAME = bytes([0x30, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])  # ContinueToSend, BS=0, STmin=0


class ELM327SocketCANBridge:
  """
  Emulates an ELM327 adapter over SocketCAN.

  Supports:
    - AT configuration commands (ATZ, ATRV, ATSP, ATE, ATH, ATL, ATS, ATDP)
    - OBD2 mode 01 (current data)
    - OBD2 mode 03 (stored DTCs)
    - OBD2 mode 09 (vehicle info / VIN)
  """

  VERSION = 'ELM327 v1.5'

  def __init__(self, interface: str | None = None):
    if interface is None:
      try:
        interface = Params().get('EOPBluetoothCANInterface', encoding='utf8') or 'can0'
      except Exception:
        interface = 'can0'
    self.interface = interface
    self._socket: socket.socket | None = None

    # ELM327 state flags
    self.echo = True
    self.headers = False
    self.linefeed = True
    self.spaces = True
    self.protocol = 'AUTO'

  # ------------------------------------------------------------------
  # Public API
  # ------------------------------------------------------------------

  def process_elm_command(self, cmd: str) -> str:
    """
    Process a single ELM327 command string and return the response.
    Input should be stripped of leading/trailing whitespace.
    """
    raw = cmd.strip().upper().replace(' ', '')
    if not raw:
      return 'OK'

    if raw.startswith('AT'):
      return self._handle_at(raw[2:])

    # Treat as OBD2 hex query
    return self._handle_obd2(raw)

  # ------------------------------------------------------------------
  # AT command handling
  # ------------------------------------------------------------------

  def _handle_at(self, cmd: str) -> str:
    if cmd == 'Z':                    # reset
      self.echo = True
      self.headers = False
      self.linefeed = True
      self.spaces = True
      self.protocol = 'AUTO'
      return self.VERSION

    if cmd == 'RV':                   # read voltage
      return '12.0V'

    if cmd == 'DP':                   # describe protocol
      return f'AUTO, ISO 15765-4 (CAN 11/500)'

    if cmd == 'DPN':                  # describe protocol number
      return 'A6'

    if cmd == 'I':                    # identify
      return self.VERSION

    if cmd.startswith('E'):
      self.echo = cmd[1:] != '0'
      return 'OK'

    if cmd.startswith('H'):
      self.headers = cmd[1:] != '0'
      return 'OK'

    if cmd.startswith('L'):
      self.linefeed = cmd[1:] != '0'
      return 'OK'

    if cmd.startswith('S') and cmd[1:].isdigit():
      self.spaces = cmd[1:] != '0'
      return 'OK'

    if cmd.startswith('SP'):          # set protocol
      self.protocol = cmd[2:]
      return 'OK'

    if cmd.startswith('SH'):          # set header (ignored, we use 7DF)
      return 'OK'

    if cmd.startswith('CRA'):         # set CAN receive address (ignored)
      return 'OK'

    if cmd.startswith('ST'):          # set timeout (ignored)
      return 'OK'

    if cmd.startswith('AR'):          # auto receive (ignored)
      return 'OK'

    logger.debug(f'Unknown AT command: AT{cmd}')
    return '?'

  # ------------------------------------------------------------------
  # OBD2 handling
  # ------------------------------------------------------------------

  def _handle_obd2(self, hex_cmd: str) -> str:
    try:
      data = bytes.fromhex(hex_cmd)
    except ValueError:
      return '?'

    if len(data) < 1:
      return '?'

    mode = data[0]
    pid = data[1] if len(data) > 1 else None

    # Build ISO 15765-4 single-frame request: [length, mode, pid, 0x00 * pad]
    payload = bytes([len(data)]) + data
    payload = payload.ljust(CAN_DATA_LEN, b'\x00')

    sock = self._get_socket()
    if sock is None:
      return 'NO DATA'

    try:
      self._can_send(sock, OBD2_FUNCTIONAL_ADDR, payload)
      frames = self._can_recv(sock)
    except OSError as e:
      logger.error(f'SocketCAN error: {e}')
      self._socket = None
      return 'NO DATA'

    # Filter response frames from OBD2 ECU range
    responses = [
      (can_id, frame_data)
      for can_id, frame_data in frames
      if can_id in OBD2_RESPONSE_RANGE
    ]

    if not responses:
      return 'NO DATA'

    return self._format_responses(responses, mode, pid)

  def _format_responses(self, responses: list, mode: int, pid: int | None) -> str:
    lines = []
    expected_mode = mode + 0x40

    for can_id, frame_data in responses:
      if len(frame_data) < 2:
        continue

      resp_mode = frame_data[1]
      if resp_mode != expected_mode:
        continue

      if self.headers:
        header = f'{can_id:03X} '
      else:
        header = ''

      sep = ' ' if self.spaces else ''
      hex_bytes = sep.join(f'{b:02X}' for b in frame_data[1:])
      lines.append(f'{header}{hex_bytes}')

    return '\r\n'.join(lines) if lines else 'NO DATA'

  # ------------------------------------------------------------------
  # SocketCAN I/O
  # ------------------------------------------------------------------

  def _get_socket(self) -> socket.socket | None:
    if self._socket is not None:
      return self._socket
    try:
      sock = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
      sock.bind((self.interface,))
      self._socket = sock
      logger.info(f'Connected to SocketCAN interface {self.interface}')
      return self._socket
    except OSError as e:
      logger.error(f'Failed to open SocketCAN {self.interface}: {e}')
      return None

  def _can_send(self, sock: socket.socket, addr: int, data: bytes) -> None:
    frame = struct.pack(CAN_HEADER_FMT, addr, len(data), 0) + data
    sock.send(frame)

  def _can_recv(self, sock: socket.socket) -> list[tuple[int, bytes]]:
    """
    Collect ECU responses with ISO 15765-2 (ISO-TP) multi-frame reassembly.

    Handles:
      SF (Single Frame, 0x0X): direct payload
      FF (First Frame, 0x1X) + CFs (Consecutive Frames, 0x2X): reassembled
    Sends FC (Flow Control, 0x30) after every FF to unblock multi-frame ECU response.
    """
    # Accumulate raw physical frames within timeout
    raw_frames = self._recv_raw(sock)

    # Group by CAN ID, reassemble ISO-TP segments per source
    reassembled: dict[int, bytes] = {}
    # pending[can_id] = (total_len, collected_bytes, next_sn)
    pending: dict[int, tuple[int, bytes, int]] = {}

    for can_id, frame_data in raw_frames:
      if not frame_data:
        continue
      frame_type = (frame_data[0] >> 4) & 0xF

      if frame_type == ISOTP_SF:
        # Single frame: payload starts at byte 1
        sf_len = frame_data[0] & 0x0F
        payload = frame_data[1:1 + sf_len]
        reassembled[can_id] = payload

      elif frame_type == ISOTP_FF:
        # First frame: 12-bit total length in bytes 0-1
        total_len = ((frame_data[0] & 0x0F) << 8) | frame_data[1]
        payload = frame_data[2:]  # First 6 bytes of data
        pending[can_id] = (total_len, payload, 1)
        # Send Flow Control to allow ECU to continue
        try:
          self._can_send(sock, can_id - 8, ISOTP_FC_FRAME)  # 0x7E0 for engine ECU
        except OSError:
          pass

      elif frame_type == ISOTP_CF:
        if can_id not in pending:
          continue
        total_len, collected, next_sn = pending[can_id]
        sn = frame_data[0] & 0x0F
        if sn != next_sn % 16:
          # Sequence error — discard this stream
          del pending[can_id]
          continue
        collected += frame_data[1:]
        if len(collected) >= total_len:
          reassembled[can_id] = collected[:total_len]
          del pending[can_id]
        else:
          pending[can_id] = (total_len, collected, next_sn + 1)

    return list(reassembled.items())

  def _recv_raw(self, sock: socket.socket) -> list[tuple[int, bytes]]:
    """Collect all raw CAN frames within CAN_RECV_TIMEOUT_S."""
    frames = []
    deadline = time.monotonic() + CAN_RECV_TIMEOUT_S
    while True:
      remaining = deadline - time.monotonic()
      if remaining <= 0:
        break
      ready, _, _ = select.select([sock], [], [], remaining)
      if not ready:
        break
      raw = sock.recv(CAN_HEADER_LEN + CAN_DATA_LEN)
      if len(raw) < CAN_HEADER_LEN + CAN_DATA_LEN:
        continue
      can_id, msg_len, _ = struct.unpack(CAN_HEADER_FMT, raw[:CAN_HEADER_LEN])
      msg_data = raw[CAN_HEADER_LEN:CAN_HEADER_LEN + msg_len]
      frames.append((can_id, msg_data))
    return frames

  def close(self) -> None:
    if self._socket:
      self._socket.close()
      self._socket = None
