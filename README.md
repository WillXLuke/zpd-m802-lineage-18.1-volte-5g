# ZPD-M802 (MediaTek MT6853) LineageOS 18.1 GSI — 5G / VoLTE / calling fix

Working system image and artifacts for MediaTek **MT6853** tablet **ZPD-M802**
(`M802_21082622`, baseband `MOLY.NR15.R3.MP6.MP.V36.3`) running
`lineage-18.1-20240121-UNOFFICIAL-arm64_bvS.img` (Android 11 GSI).

## Result

- 5G NR SA working (`NR_SA`, China Telecom `46011`, n78 / n1)
- IMS registered: `+CIREGU: 1,5`, `+CIREG: 2,1,5`
- VoLTE calling works: IMS call `ESTABLISHED`, SIP 200; test call `10000` succeeded
- Signal meter fixed: NR RSRP -104 dBm maps to 3/4 bars instead of 1/4
- All VoLTE/IMS props baked into system image init rc

## Final image

Large flashable images live in the local workspace (not committed to Git because of
GitHub's 100 MB file limit). The fastboot-flashable sparse image and checksum are
attached to the GitHub release:

https://github.com/WillXLuke/zpd-m802-lineage-18.1-volte-5g/releases/tag/v1.0

Local paths:

```
/home/durian/Desktop/gsi_work/ZPD-M802_lineage-18.1-20240121-UNOFFICIAL-arm64_bvS_5G_VoLTE.img
/home/durian/Desktop/gsi_work/ZPD-M802_lineage-18.1-20240121-UNOFFICIAL-arm64_bvS_5G_VoLTE_sparse.img
/home/durian/Desktop/gsi_work/ZPD-M802_lineage-18.1-20240121-UNOFFICIAL-arm64_bvS_5G_VoLTE.sha256
```

Flash:

```sh
adb reboot fastboot
fastboot flash system ZPD-M802_lineage-18.1-20240121-UNOFFICIAL-arm64_bvS_5G_VoLTE_sparse.img
fastboot reboot
```

See `ZPD-M802_BUILD_NOTES.txt` for full verification notes.

## What was changed

### 1. IMS registration (VoLTE)
RIL was sending `AT+EIMSCFG=1,1,0,0,1,1` (ViLTE enabled).
MT6853 fails IMS registration with ViLTE bit set and dynamic IMS enabled.

Baked into `/system/etc/init/zz_mtk_volte_fix.rc` and applied on
`early-init`, `init`, `early-boot`, and `vendor.ril.mtk=1`:

```
persist.vendor.vilte_support=0
persist.vendor.mtk.vilte.enable=0
persist.vendor.mtk_dynamic_ims_switch=0
persist.dbg.volte_avail_ovr=1
persist.vendor.mtk_ct_volte_support=1
persist.vendor.mtk.volte.enable=3
persist.vendor.radio.volte_state=3
persist.vendor.volte_support=1
```

Result: RIL sends `AT+EIMSCFG=1,0,0,0,1,1`; modem registers IMS.

### 2. Calling crash fixes
- `framework-mtk11.jar` (`/system/framework/framework-mtk.jar`)
  - `ImsCallSession.miSession` non-final
  - `ImsCallSession$IImsCallSessionListenerProxy` public
  - MTK `ImsCallSession$Listener` callback stubs added
  - `ImsCallSessionListener` transfer callback stubs added
- `ims-common-mtk5.jar` (`/system/framework/ims-common-mtk.jar`)
  - `ImsManager.createCallSession(ImsCallProfile)` private -> protected
- `ImsService_patched_signed6.apk` (`/system/priv-app/ImsService/ImsService.apk`)
  - `onTurnOnIms` calls `turnOnIms()` + `turnOnVolte()`
  - `ImsCallSessionProxy` no longer calls `ImsVTProviderUtil.getInstance()` on Binder thread
  - IMS bearer confirm + VT init fixes
- `mediatek-ims-common-patched3.jar` (`/system/framework/mediatek-ims-common.jar`)
  - `MtkImsManager` factoryReset / VoLTE enabled fixes

### 3. 5G signal meter fix
Device is on China Telecom 5G n78 (NR-ARFCN 627264, 3408.96 MHz).
Actual signal: RSRP -102..-105 dBm, RSRQ -3..-6 dB, SINR +2..+10 dB.
LTE B3 fallback measured RSRP -94 dBm / RSSNR 18 dB / 4 bars.

GSI carrier default used Android-12 thresholds `[-110, -90, -80, -65]`
which mapped RSRP -104 dBm to 1 bar. Fixed in `framework-mtk11.jar`:
`CarrierConfigManager` and `CellSignalStrengthNr` defaults use Android 11
thresholds `[-125, -115, -105, -95]` dBm → RG -104 maps to 3 bars.

## Repository contents

- `framework-mtk11.jar`, `ims-common-mtk5.jar`, `telephony-common-mtk4.jar`
- `mediatek-ims-common-patched3.jar`, `mediatek-telephony-base-patched.jar`
- `ImsService_patched_signed6.apk`, `MtkTeleService_patched_signed.apk`
- `MtkCarrierConfig_signed2.apk`, `mediatek-res_signed.apk`, `mtk-stubs.jar`
- `scripts/zz_mtk_volte_fix.rc`, `scripts/debugfs_final_system.txt`
- `scripts/scan_inaccess.py`, `scripts/apply_access_fixes2.py`
- `debugfs_cmds*.txt`, `init.environ*.rc`, SELinux/privapp configs
- `ZPD-M802_BUILD_NOTES.txt`, image `.sha256`

## Notes / limitations

- No stock ROM/firmware backup; vendor partition left stock.
- Modem NV also has `SBP_HVOLTE_ENABLE=1` and `SBP_CT_HVOLTE_DEFAULT_VOPS_MODE=1` set via `AT+ESBP=5`.
- Platform signing keys are NOT in this repository.
- Large `.img` files are intentionally ignored by Git; flashable sparse image + SHA256 are attached to release `v1.0`, raw image remains local.
