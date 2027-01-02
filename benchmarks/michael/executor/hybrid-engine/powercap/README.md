# R9700 power cap for the deployed Nano split (ai-02)

- **User decision, 2027-01-02:** 210 W ("210w for -3% seems very reasonable"). Source: the E+vision sweep in `../crucible-split/receipts/pwsweep-Evis.jsonl`.
- **Persistence:** `r9700-powercap.service` (enabled, oneshot, `Before=user@1000.service`) runs `r9700-powercap.sh 210` at boot.
  - It finds the R9700 by PCI id 1002:7551, not by card number.
  - It retries 5× on a write failure such as EBUSY.
  - It always exits 0 (log and continue), so it can't fail the boot.
- **Applied 2027-01-02 ~01:05Z** with the server running. It took on the first write: `power1_cap=210 W` (0000:c3:00.0, hwmon8).
- **Check:** N=8 on E+vision with the co-resident stack idle gave 347.7 and 346.8 tok/s (min per stream 43.3). The sweep predicted 345 at 210 W (355.7 at 300 W).
- **Revert:** `sudo systemctl disable --now r9700-powercap`, then write 300000000 to power1_cap, or reboot.
