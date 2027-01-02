# Draws what Aarav sees on his phone in shots 17 to 21: notifications, the chat with Meera, the feed. Invented names and a plain design, no real app.
Add-Type -AssemblyName System.Drawing
$out = "$PSScriptRoot\pictures"
function Get-Colour($c, $a = 255) { $q = [Drawing.ColorTranslator]::FromHtml($c); return [Drawing.Color]::FromArgb($a, $q.R, $q.G, $q.B) }
function New-Sheet($w, $h, $top, $low) {
  $b = New-Object Drawing.Bitmap $w, $h; $g = [Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'
  if ($top) { $r = New-Object Drawing.Rectangle 0, 0, $w, $h; $g.FillRectangle((New-Object Drawing.Drawing2D.LinearGradientBrush $r, (Get-Colour $top), (Get-Colour $low), 90), $r) }; return $b, $g
}
function Add-Text($g, $s, $x, $y, $size, $c, $style = 'Regular', $align = 'Near', $face = 'Segoe UI') {
  $f = New-Object Drawing.Font $face, $size, ([Drawing.FontStyle]::$style), ([Drawing.GraphicsUnit]::Pixel); $m = New-Object Drawing.StringFormat; $m.Alignment = $align; $m.LineAlignment = 'Center'
  $g.DrawString($s, $f, (New-Object Drawing.SolidBrush (Get-Colour $c)), [float]$x, [float]$y, $m)
}
function Add-Pill($g, $x, $y, $w, $h, $c, $a = 255, $round = 56) {
  $p = New-Object Drawing.Drawing2D.GraphicsPath; $d = [math]::Min($h, $round); $p.AddArc($x, $y, $d, $d, 180, 90); $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90); $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90); $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90); $p.CloseFigure()
  $g.FillPath((New-Object Drawing.SolidBrush (Get-Colour $c $a)), $p)
}
function Add-Dot($g, $x, $y, $r, $c) { $g.FillEllipse((New-Object Drawing.SolidBrush (Get-Colour $c)), [float]($x - $r), [float]($y - $r), [float](2 * $r), [float](2 * $r)) }
function Save($b, $g, $name) { $g.Dispose(); $b.Save("$out\$name.png"); $b.Dispose() }
$W = 680; $H = 1420; $ink = '#1f2a33'; $soft = '#5f6d78'

# ---------- 17: the lock screen and its three messages ----------
$b, $g = New-Sheet $W $H '#2f4a63' '#7f9aa8'
Add-Text $g '8:43' 340 210 200 '#ffffff' 'Bold' 'Center'; Save $b $g 'lock-843'
foreach ($q in @('card-papa', 'Papa', @('3 missed calls'), '#c8442f'), @('card-meera', 'Meera', @('Kal raat bhi call nahi kiya.', 'We need to talk.'), '#8a5fa3'), @('card-nikhil', 'Nikhil', @('Bhai, aaj milna hai.'), '#b98a2f')) {
  $high = 160 + 62 * $q[2].Count; $b, $g = New-Sheet 632 $high
  Add-Pill $g 0 0 632 $high '#f7f9f9' 255 70; Add-Dot $g 74 ($high / 2) 46 $q[3]
  if ($q[1] -eq 'Papa') { $pen = New-Object Drawing.Pen (Get-Colour '#ffffff'), 13; $pen.StartCap = $pen.EndCap = 'Round'; $g.DrawArc($pen, 50, [int]($high / 2 - 6), 48, 42, 200, 140); $g.DrawLine($pen, 60, [int]($high / 2 - 22), 74, [int]($high / 2 - 10)); $g.DrawLine($pen, 74, [int]($high / 2 - 10), 90, [int]($high / 2 - 26)) }
  else { Add-Text $g $q[1].Substring(0, 1) 75 ($high / 2 + 2) 58 '#ffffff' 'Bold' 'Center' }
  Add-Text $g $q[1] 142 62 52 $ink 'Bold'; Add-Text $g $(if ($q[1] -eq 'Nikhil') { 'now' } else { '' }) 590 62 34 $soft 'Regular' 'Far'
  $y = 130; foreach ($s in $q[2]) { Add-Text $g $s 142 $y 42 $(if ($q[1] -eq 'Papa') { '#b8392a' } else { '#33414c' }); $y += 60 }
  Save $b $g $q[0]
}

# ---------- 18, 19: the chat ----------
$rows = 'qwertyuiop', 'asdfghjkl', 'zxcvbnm'
function Add-Chat($g, [switch]$sent) {
  $g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour '#34566b')), 0, 0, 680, 150); Add-Dot $g 120 84 44 '#8a5fa3'; Add-Text $g 'M' 121 86 52 '#ffffff' 'Bold' 'Center'; Add-Text $g 'Meera' 186 84 56 '#ffffff' 'Bold'
  $pen = New-Object Drawing.Pen (Get-Colour '#ffffff'), 8; $pen.StartCap = $pen.EndCap = 'Round'; $g.DrawLines($pen, [Drawing.Point[]]@((New-Object Drawing.Point 48, 60), (New-Object Drawing.Point 26, 84), (New-Object Drawing.Point 48, 108)))
  $y = if ($sent) { 196 } else { 330 }
  Add-Pill $g 26 $y 570 96 '#ffffff'; Add-Text $g 'Kal raat bhi call nahi kiya.' 54 ($y + 47) 42 $ink
  Add-Pill $g 26 ($y + 114) 370 96 '#ffffff'; Add-Text $g 'We need to talk.' 54 ($y + 161) 42 $ink
  # the writing line and the keys
  Add-Pill $g 20 700 546 104 '#ffffff' 255 100; Add-Dot $g 622 752 50 '#2f8f83'
  $g.FillPolygon((New-Object Drawing.SolidBrush (Get-Colour '#ffffff')), [Drawing.Point[]]@((New-Object Drawing.Point 602, 726), (New-Object Drawing.Point 650, 752), (New-Object Drawing.Point 602, 778), (New-Object Drawing.Point 612, 752)))
  $g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour '#c5ccd1')), 0, 828, 680, 592)
  for ($r = 0; $r -lt 3; $r++) { $n = $rows[$r].Length; $x0 = (680 - $n * 66) / 2; for ($i = 0; $i -lt $n; $i++) { Add-Pill $g ($x0 + $i * 66 + 4) (850 + $r * 122) 58 102 '#fbfcfc' 255 20; Add-Text $g $rows[$r][$i] ($x0 + $i * 66 + 33) (899 + $r * 122) 46 $ink 'Regular' 'Center' } }
  Add-Pill $g 8 1094 90 102 '#a9b3ba' 255 20; Add-Pill $g 582 1094 90 102 '#a9b3ba' 255 20; Add-Text $g ([string][char]0x232B) 627 1144 46 $ink 'Regular' 'Center' 'Segoe UI Symbol'; Add-Text $g ([string][char]0x21E7) 53 1144 46 $ink 'Regular' 'Center' 'Segoe UI Symbol'
  Add-Pill $g 8 1216 110 102 '#a9b3ba' 255 20; Add-Text $g '123' 63 1266 38 $ink 'Regular' 'Center'; Add-Pill $g 132 1216 400 102 '#fbfcfc' 255 20; Add-Pill $g 546 1216 126 102 '#2f8f83' 255 20
}
$b, $g = New-Sheet $W $H '#dfe5e6' '#d3dbdd'; Add-Chat $g; Save $b $g 'chat'
$b, $g = New-Sheet $W $H '#dfe5e6' '#d3dbdd'; Add-Chat $g -sent; Save $b $g 'chat-low'
$b, $g = New-Sheet 560 212; Add-Pill $g 0 0 560 212 '#bfe3d6' 255 56; Add-Text $g 'Office pahunch ke' 30 54 44 $ink; Add-Text $g 'call karta hoon.' 30 112 44 $ink; Add-Text $g "8:51  $([char]0x2713)" 530 176 32 $soft 'Regular' 'Far' 'Segoe UI Symbol'; Save $b $g 'bubble'
$say = 'Sorry, so gaya tha'
for ($i = 0; $i -le $say.Length; $i++) {
  $b, $g = New-Sheet 500 84; $g.Clear((Get-Colour '#ffffff')); $s = $say.Substring(0, $i)
  if ($i) { Add-Text $g $s 6 41 46 $ink } else { Add-Text $g 'Message' 6 41 46 '#9aa5ad' }
  $f = New-Object Drawing.Font 'Segoe UI', 46, ([Drawing.FontStyle]::Regular), ([Drawing.GraphicsUnit]::Pixel); $m = [Drawing.StringFormat]::GenericTypographic.Clone(); $m.FormatFlags = $m.FormatFlags -bor [Drawing.StringFormatFlags]::MeasureTrailingSpaces
  $x = if ($i) { 17 + $g.MeasureString($s, $f, 2000, $m).Width } else { 8 }; $g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour '#2f8f83')), [float]$x, 12, 5, 60); Save $b $g ("type-{0:d2}" -f $i)
}
$b, $g = New-Sheet 500 84; $g.Clear((Get-Colour '#ffffff')); Add-Text $g 'Office pahunch ke call karta' 6 41 37 $ink; Save $b $g 'type-office'

# ---------- 20: the feed ----------
$b, $g = New-Sheet $W $H '#fafbfb' '#f4f6f6'
Add-Text $g 'Home' 34 84 62 $ink 'Bold'; $g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour '#dfe4e6')), 0, 146, 680, 4)
Add-Dot $g 78 226 48 '#4f6f8a'; Add-Text $g 'R' 79 228 56 '#ffffff' 'Bold' 'Center'; Add-Text $g 'Rohan' 148 206 50 $ink 'Bold'; Add-Text $g '2 h' 148 256 36 $soft
$g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour '#c9d0d3')), 0, 306, 680, 700)
Add-Text $g 'Finally made it.' 34 1076 64 $ink 'Bold'; Add-Text $g '248 likes    61 comments' 34 1156 38 $soft; $g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour '#dfe4e6')), 0, 1204, 680, 4)
Add-Dot $g 78 1284 48 '#a0674a'; Add-Text $g 'S' 79 1286 56 '#ffffff' 'Bold' 'Center'; Add-Text $g 'Shreya' 148 1264 50 $ink 'Bold'; Save $b $g 'feed'
"$((Get-ChildItem $out -File | ? { $_.Name -match 'card|chat|type|bubble|feed|lock-843' }).Count) pictures"
