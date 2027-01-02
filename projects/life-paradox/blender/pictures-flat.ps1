# Draws the flat pictures of Aarav's room: the phone screens, the unpaid bills, the poster.
Add-Type -AssemblyName System.Drawing
$out = "$PSScriptRoot\pictures"
function Get-Colour($c, $a = 255) { $q = [Drawing.ColorTranslator]::FromHtml($c); return [Drawing.Color]::FromArgb($a, $q.R, $q.G, $q.B) }
function New-Sheet($w, $h, $top, $low) {
  $b = New-Object Drawing.Bitmap $w, $h; $g = [Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'
  $r = New-Object Drawing.Rectangle 0, 0, $w, $h; $g.FillRectangle((New-Object Drawing.Drawing2D.LinearGradientBrush $r, (Get-Colour $top), (Get-Colour $low), 90), $r); return $b, $g
}
function Add-Text($g, $s, $x, $y, $size, $c, $face = 'Segoe UI', $style = 'Regular', $align = 'Center', $a = 255) {
  $f = New-Object Drawing.Font $face, $size, ([Drawing.FontStyle]::$style), ([Drawing.GraphicsUnit]::Pixel); $m = New-Object Drawing.StringFormat; $m.Alignment = $align; $m.LineAlignment = 'Center'
  $g.DrawString($s, $f, (New-Object Drawing.SolidBrush (Get-Colour $c $a)), [float]$x, [float]$y, $m)
}
function Add-Pill($g, $x, $y, $w, $h, $c, $a = 255) {
  $p = New-Object Drawing.Drawing2D.GraphicsPath; $d = [math]::Min($h, 90); $p.AddArc($x, $y, $d, $d, 180, 90); $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90); $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90); $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90); $p.CloseFigure()
  $g.FillPath((New-Object Drawing.SolidBrush (Get-Colour $c $a)), $p)
}
$W = 680; $H = 1420
foreach ($q in @('alarm-730', '7:30'), @('alarm-750', '7:50')) {
  $b, $g = New-Sheet $W $H '#f3b562' '#d9683f'
  Add-Text $g 'Alarm' 340 250 78 '#4a1f14' 'Segoe UI Semibold'
  Add-Text $g $q[1] 340 480 292 '#fffaf0' 'Segoe UI' 'Bold'
  Add-Pill $g 90 830 500 170 '#fffaf0'; Add-Text $g 'Snooze' 340 912 88 '#a8432a' 'Segoe UI Semibold'
  Add-Pill $g 90 1060 500 170 '#7d2f22' 235; Add-Text $g 'Stop' 340 1142 88 '#fff1e2' 'Segoe UI Semibold'
  $g.Dispose(); $b.Save("$out\$($q[0]).png"); $b.Dispose()
}
# the lock screen: at the touch, while the morning runs, and too late
foreach ($q in '7:30', '7:36', '7:42', '7:47', '7:50', '8:42') {
  $b, $g = New-Sheet $W $H '#2f4a63' '#7f9aa8'
  Add-Text $g $q 340 420 300 '#ffffff' 'Segoe UI' 'Bold'
  if ($q -eq '8:42') {
    Add-Pill $g 50 760 580 230 '#f6f8f8' 240; $g.FillEllipse((New-Object Drawing.SolidBrush (Get-Colour '#c8442f')), 82, 822, 104, 104); Add-Text $g '3' 134 875 74 '#ffffff' 'Segoe UI' 'Bold'
    Add-Text $g 'Missed alarms' 212 836 58 '#22303a' 'Segoe UI Semibold' 'Regular' 'Near'; Add-Text $g '8:00  8:15  8:30' 212 916 50 '#566570' 'Segoe UI' 'Regular' 'Near'
  } elseif ($q -in '7:30', '7:50') { Add-Text $g 'Snoozed' 340 690 76 '#dfe9ee' }
  $g.Dispose(); $b.Save("$out\lock-$($q.Replace(':', '')).png"); $b.Dispose()
}
# two unpaid bills
foreach ($q in @('bill-1', 'ELECTRICITY BILL', '#2d5f8a', 'UNPAID'), @('bill-2', 'RENT', '#7a4a2c', '2nd REMINDER')) {
  $b, $g = New-Sheet 900 1200 '#f4f1e8' '#ebe6d9'
  $g.FillRectangle((New-Object Drawing.SolidBrush (Get-Colour $q[2])), 0, 0, 900, 170); Add-Text $g $q[1] 450 88 78 '#ffffff' 'Segoe UI' 'Bold'
  $pen = New-Object Drawing.Pen (Get-Colour '#9aa0a2'), 9
  foreach ($y in 270, 330, 390, 520, 580, 640, 700, 830, 890) { $g.DrawLine($pen, 80, $y, 80 + 300 + ($y * 37 % 230), $y); $g.DrawLine($pen, 690, $y, 820, $y) }
  $s = $g.Save(); $g.TranslateTransform(470, 1010); $g.RotateTransform(-9); $red = Get-Colour '#c23b2e'; $size = if ($q[3].Length -gt 8) { 84 } else { 128 }
  $g.DrawRectangle((New-Object Drawing.Pen $red, 14), -340, -85, 680, 170); Add-Text $g $q[3] 0 4 $size '#c23b2e' 'Segoe UI' 'Bold'; $g.Restore($s)
  $g.Dispose(); $b.Save("$out\$($q[0]).png"); $b.Dispose()
}
Get-ChildItem $out -File | ? { $_.Name -match 'alarm|lock|bill' } | % { "$($_.Name) $([math]::Round($_.Length / 1kb)) KB" }
