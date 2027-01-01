#!/usr/bin/env bash
# Bindet die geprüften Originalfunktionen ohne interaktiven Einstieg ein.
set -euo pipefail
manager=$1
shift
source <(sed '$d' "$manager")
need_umr
select_asic
require_bc250_for_write
case "$1" in
  read)
    read_driver_wgp_masks || exit 2
    mask_csv driver_masks
    for reg in "$REG_SPI" "$REG_CC"; do
        for row in 0 1 2 3; do
            read_reg_bank "$reg" "$((row/2))" "$((row%2))"
        done
    done
    read_reg_bank "$REG_RLC" 0 0
    ;;
  set)
    target_masks=("$2" "$3" "$4" "$5")
    apply_target_masks
    ;;
  restore)
    shift
    # Zusätzlich zur SPI-Tabelle den ursprünglichen Harvest- und RLC-Zustand zurücksetzen.
    for row in 0 1 2 3; do
        write_reg_bank "$REG_SPI" "$1" "$((row/2))" "$((row%2))"
        shift
    done
    for row in 0 1 2 3; do
        write_reg_bank "$REG_CC" "$1" "$((row/2))" "$((row%2))"
        shift
    done
    try_write_reg_global "$REG_RLC" "$1"
    ;;
  *) exit 2 ;;
esac
