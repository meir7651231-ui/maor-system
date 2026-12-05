#!/usr/bin/env bash
# סריקת פצצות-זמן (הפעלה 584): הסוויטה המלאה בשעון מוזז קדימה. ברירת מחדל: +30 +90 +400 +800 ימים.
# שימוש: scripts/time_sweep.sh [ימים...]   (דורש time-machine; pytest-xdist אופציונלי)
set -u
cd "$(dirname "$0")/.."
python3 -c "import time_machine" 2>/dev/null || { echo "✖ חסר time-machine (כלי מקומי, מחוץ לקובץ-הנעילה — להתקין בסביבה וירטואלית נפרדת)"; exit 2; }
par=(); python3 -c "import xdist" 2>/dev/null && par=(-n auto)
days=("$@"); [ ${#days[@]} -eq 0 ] && days=(30 90 400 800)
rc=0
for d in "${days[@]}"; do
  echo "══ +$d ימים"
  GABI_TIME_SHIFT_DAYS=$d PYTHONPATH="scripts${PYTHONPATH:+:$PYTHONPATH}" \
    python3 -m pytest -p time_shift_plugin -q -p no:cacheprovider "${par[@]}" 2>&1 \
    | grep -E "^(FAILED|ERROR)|passed|failed" | tail -40
  [ "${PIPESTATUS[0]}" -eq 0 ] || rc=1
done
exit $rc
