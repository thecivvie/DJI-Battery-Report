#!/bin/bash
# Copyright (c) 2026 Sean
# SPDX-License-Identifier: MIT

set -u
export PATH="$HOME/.venvs/djirecord/bin:$PATH" 

APP_ID="com.dji.golite"
REMOTE_DIR="Documents/FlightRecords"
LOCAL_DIR="$HOME/DJI-FlightRecords"
REPORT_SCRIPT="$HOME/dji-battery-report.py"

mkdir -p "$LOCAL_DIR"

if ! command -v idevice_id >/dev/null 2>&1; then
    echo "ERROR: idevice_id is not installed."
    exit 1
fi

if ! command -v afcclient >/dev/null 2>&1; then
    echo "ERROR: afcclient is not installed."
    exit 1
fi

if [ ! -x "$REPORT_SCRIPT" ]; then
    echo "ERROR: Battery report script not found or not executable:"
    echo "  $REPORT_SCRIPT"
    exit 1
fi

if [ -z "${DJI_API_KEY:-}" ]; then
    echo "ERROR: DJI_API_KEY is not set."
    echo
    echo "Set it first with:"
    echo "  export DJI_API_KEY='your-key'"
    exit 1
fi

if ! idevice_id -l | grep -q .; then
    echo "ERROR: No unlocked/trusted iPhone detected."
    echo "Connect the iPhone, unlock it, and try again."
    exit 1
fi

echo "Reading DJI Fly flight records from iPhone..."

LISTING="$(afcclient --documents "$APP_ID" ls "$REMOTE_DIR" 2>&1)"
STATUS=$?

if [ $STATUS -ne 0 ]; then
    echo "ERROR: Could not read DJI Fly FlightRecords."
    echo "$LISTING"
    exit 1
fi

NEW=0
EXISTING=0
FAILED=0

while IFS= read -r FILE; do
    case "$FILE" in
        FlightRecord_*.txt)
            DEST="$LOCAL_DIR/$FILE"

            if [ -f "$DEST" ]; then
                EXISTING=$((EXISTING + 1))
                continue
            fi

            echo "Downloading: $FILE"

            if afcclient --documents "$APP_ID" \
                get "$REMOTE_DIR/$FILE" "$DEST" >/dev/null 2>&1; then
                NEW=$((NEW + 1))
            else
                echo "  FAILED: $FILE"
                rm -f "$DEST"
                FAILED=$((FAILED + 1))
            fi
            ;;
    esac
done <<< "$LISTING"

TOTAL=$(find "$LOCAL_DIR" -maxdepth 1 -type f -name 'FlightRecord_*.txt' | wc -l | tr -d ' ')

echo
echo "Flight record sync complete."
echo "  Downloaded now: $NEW"
echo "  Already present: $EXISTING"
echo "  Failed:          $FAILED"
echo "  Local total:     $TOTAL"
echo

if [ "$TOTAL" -eq 0 ]; then
    echo "ERROR: No FlightRecord_*.txt files are available locally."
    exit 1
fi

echo "Generating DJI battery report..."
echo

python3.12 "$REPORT_SCRIPT" "$LOCAL_DIR"
REPORT_STATUS=$?

if [ $REPORT_STATUS -ne 0 ]; then
    echo
    echo "ERROR: Battery report generation failed."
    exit $REPORT_STATUS
fi

TODAY="$(date +%Y-%m-%d)"
PDF="$HOME/DJI-Battery-Reports/DJI-Battery-Report-$TODAY.pdf"

if [ -f "$PDF" ]; then
    echo
    echo "Opening:"
    echo "  $PDF"
    open "$PDF"
fi
