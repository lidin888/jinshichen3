# WiFi & Bluetooth Hardware

> **Last Updated:** 2026-03-17

## Platform Summary

| Platform | Module | Interface | WiFi | BT | Driver | BSP Status |
|----------|--------|-----------|------|----|---------| -----------|
| **RK3588** | RTL8822CE | PCIe | 802.11ac | 5.0 | `rtw88_8822ce` | ✅ Supported |
| **RK3576** | AP6275P | SDIO | 802.11ax | 5.2 | `brcmfmac` | ✅ Rongpin BSP |

---

## RK3588: RTL8822CE (PCIe)

**Status:** ✅ Working

| Component | Driver | Status |
|-----------|--------|--------|
| WiFi | `rtw88_8822ce` | ✅ Mainline 5.10+ |
| Bluetooth | `btrtl` + `btusb` | ✅ Mainline |
| Firmware | `linux-firmware` | ✅ Available |

```bash
# Verify
lspci | grep -i realtek   # PCIe device
iw dev wlan0 info         # WiFi
hciconfig hci0            # Bluetooth
```

---

## RK3576: AP6275P (SDIO)

**Status:** ✅ Supported (Rongpin BSP has driver example)

| Component | Driver | Status |
|-----------|--------|--------|
| WiFi | `brcmfmac` | ✅ Mainline 6.8+ / Rongpin BSP |
| Bluetooth | `btbcm` + `hci_uart` | ✅ Mainline / Rongpin BSP |
| Firmware | `brcmfmac43752-sdio.*` | ✅ Available from BSP |

### BSP References

- **Rongpin PRO-RK3576** - Board includes AP6275P driver example in SDK
- **Orange Pi 5B** - Uses same AP6275P module, firmware available
- **Rockchip SDK 1.4.0+** - Includes brcmfmac support

### Required Firmware

```
/lib/firmware/brcm/
├── brcmfmac43752-sdio.bin      # WiFi firmware
├── brcmfmac43752-sdio.clm_blob # Regulatory
├── brcmfmac43752-sdio.txt      # NVRAM (board-specific)
└── BCM4375C0.hcd               # BT patchram
```

### Mainline Support References

- [AP6275P patches (LWN)](https://lwn.net/Articles/987529/)
- [Patchwork v11](https://patchew.org/linux/20240816020635.1273911-1-jacobe.zang@wesion.com/)
- [Rongpin RK3576 Board](https://www.alibaba.com/product-detail/RK3576-development-board-RK3576-core-board_1601251715308.html)

---

## GPIO Mapping

### RK3576 AP6275P Pins

| Function | GPIO | Notes |
|----------|------|-------|
| WIFI_REG_ON | GPIO0_C7 | Power enable |
| WIFI_HOST_WAKE | GPIO0_A0 | IRQ |
| BT_REG_ON | GPIO0_C6 | BT power |
| BT_UART_TX/RX | GPIO3_A0/A1 | HCI UART |

---

## Next Steps (RK3576)

1. ~~**Check BSP**~~ ✅ Rongpin BSP includes AP6275P driver example
2. **Copy firmware** - Extract brcmfmac43752 files from Rongpin/Orange Pi BSP
3. **Adapt NVRAM** - Customize `.txt` file for EOP board if needed
4. **Device tree** - Port AP6275P DTS from Rongpin example
5. **Test BluetoothD** - Verify BLE GATT works with BCM chip

---

## Tracking

| Item | RK3588 | RK3576 |
|------|--------|--------|
| WiFi Driver | ✅ Done | ✅ Rongpin BSP |
| BT Driver | ✅ Done | ✅ Rongpin BSP |
| Firmware | ✅ Done | ✅ Available |
| Device Tree | ✅ Done | 🏗️ Port from example |
| BluetoothD | ✅ Done | ✅ Compatible |
