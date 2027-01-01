# shellcheck shell=bash
# Chargé par les autres scripts : leurs messages sont en français sur un système en français, en anglais partout ailleurs. LANGUE=fr ou LANGUE=en force le choix.
langue="${LANGUE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
if [[ $langue == fr* ]]; then LANGUE=fr; else LANGUE=en; fi
export LANGUE  # les outils en Python suivent
dit() { if [ "$LANGUE" = fr ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }  # dit <en français> <en anglais>
