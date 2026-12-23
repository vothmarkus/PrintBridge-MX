set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export PPD="${PPD:-/opt/mx/m262x.ppd}"
filter=${FILTER:-/usr/lib/cups/filter/rastertoqpdl}
grep -q 'cupsCompression 17' "$PPD"
gs -q -dBATCH -dNOPAUSE -sDEVICE=cups -sPAPERSIZE=a4 -r600 -dcupsCompression=17 -dcupsBitsPerColor=1 -dcupsColorSpace=3 -sOutputFile="$d/test.ras" -c '/Helvetica findfont 24 scalefont setfont 72 700 moveto (PrintBridge MX) show showpage'
"$filter" 1 test Test 1 "PageSize=A4" <"$d/test.ras" >"$d/test.spl" 2>"$d/log" || { cat "$d/log"; exit 1; }
if grep -q '^ERROR:' "$d/log" || ! grep -q '^PAGE: 1 1' "$d/log" || ! grep -aq 'ENTER LANGUAGE = QPDL' "$d/test.spl" || [ "$(wc -c <"$d/test.spl")" -lt 1000 ]; then
 cat "$d/log"; exit 1
fi
echo "SpliX A4/600 dpi OK: $(wc -c <"$d/test.spl") Bytes"
