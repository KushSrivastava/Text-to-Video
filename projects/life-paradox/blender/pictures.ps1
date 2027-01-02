# Draws the flat pictures that lie on the props: diary pages, cover, handkerchief, clock face. The words are those of the approved shot list.
Add-Type -AssemblyName System.Drawing
$out = "$PSScriptRoot\pictures"; New-Item -ItemType Directory -Force $out | Out-Null
function New-Sheet($w, $h, $back) { $b = New-Object Drawing.Bitmap $w, $h; $g = [Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'; $g.Clear([Drawing.ColorTranslator]::FromHtml($back)); return $b, $g }
function Get-Pen($c, $w) { $p = New-Object Drawing.Pen ([Drawing.ColorTranslator]::FromHtml($c)), $w; $p.StartCap = 'Round'; $p.EndCap = 'Round'; $p.LineJoin = 'Round'; return $p }
$ink = '#28324f'; $W = 1000; $H = 1240
# a ruled page; side 1 = right page (spine on the left), -1 = left page
function New-Page($name, $side, $rows) {
  $b, $g = New-Sheet $W $H '#f5ecd7'
  # darker towards the spine
  for ($i = 0; $i -lt 170; $i++) { $a = [int](95 * [math]::Pow(1 - $i / 170, 1.8)); $p = New-Object Drawing.Pen ([Drawing.Color]::FromArgb($a, 120, 92, 60)), 1.6; $x = if ($side -gt 0) { $i } else { $W - 1 - $i }; $g.DrawLine($p, $x, 0, $x, $H) }
  $line = Get-Pen '#a9bfcf' 2.4; for ($y = 190; $y -lt $H - 60; $y += 118) { $g.DrawLine($line, 70, $y, $W - 60, $y) }
  $font = New-Object Drawing.Font 'Segoe Print', 58, ([Drawing.FontStyle]::Regular), ([Drawing.GraphicsUnit]::Pixel); $brush = New-Object Drawing.SolidBrush ([Drawing.ColorTranslator]::FromHtml($ink))
  foreach ($r in $rows) {
    $y = 190 + 118 * $r.line; $x = 120
    if ($r.box) { $pen = Get-Pen $ink 6; $g.DrawPolygon($pen, [Drawing.PointF[]]@([Drawing.PointF]::new(112, $y - 62), [Drawing.PointF]::new(168, $y - 64), [Drawing.PointF]::new(170, $y - 8), [Drawing.PointF]::new(111, $y - 6)))
      if ($r.done) { $g.DrawLines((Get-Pen $ink 9), [Drawing.PointF[]]@([Drawing.PointF]::new(118, $y - 40), [Drawing.PointF]::new(142, $y - 15), [Drawing.PointF]::new(196, $y - 94))) } ; $x = 205 }
    elseif ($r.in) { $x = 205 }
    $s = $g.Save(); $g.TranslateTransform($x, $y - 82); $g.RotateTransform(-1); $f = if ($r.big) { New-Object Drawing.Font 'Segoe Print', 74, ([Drawing.FontStyle]::Regular), ([Drawing.GraphicsUnit]::Pixel) } else { $font }; if ($r.big) { $g.TranslateTransform(0, -20) }
    $g.DrawString($r.text, $f, $brush, 0, 0); $g.Restore($s)
  }
  if ($name -eq 'title') { $g.DrawBezier((Get-Pen $ink 6), 125, 690, 300, 676, 480, 690, 640, 680) }
  $g.Dispose(); $b.Save("$out\$name.png"); $b.Dispose()
}
New-Page 'title' 1 @(@{line = 2; text = 'Things I want'; big = 1 }, @{line = 3; text = 'to do before'; big = 1 }, @{line = 4; text = "it$([char]0x2019)s too late"; big = 1 })
New-Page 'page1' 1 @(@{line = 2; text = 'See the mountains'; box = 1 }, @{line = 4; text = 'Learn to drive'; box = 1 })
New-Page 'page2' 1 @(@{line = 2; text = 'Take a proper'; box = 1 }, @{line = 3; text = 'holiday'; in = 1 }, @{line = 5; text = 'Get new specs'; box = 1; done = 1 })
New-Page 'page3' 1 @(@{line = 2; text = 'Spend more time'; box = 1 }, @{line = 3; text = 'with family'; in = 1 })
New-Page 'blank' -1 @()
# the cover
$b, $g = New-Sheet $W $H '#7d2f33'
$g.FillRectangle((New-Object Drawing.SolidBrush ([Drawing.ColorTranslator]::FromHtml('#5c2024'))), 0, 0, 95, $H); $g.DrawLine((Get-Pen '#4a181c' 5), 95, 0, 95, $H); $g.DrawRectangle((Get-Pen '#a9575a' 7), 170, 80, $W - 250, $H - 160)
$g.Dispose(); $b.Save("$out\cover.png"); $b.Dispose()
# the handkerchief
$b, $g = New-Sheet 600 440 '#f3f1ea'
foreach ($x in 70, 100, 500, 530) { $g.DrawLine((Get-Pen '#7fa0b8' 9), $x, 0, $x, 440) }; foreach ($y in 60, 88, 350, 378) { $g.DrawLine((Get-Pen '#7fa0b8' 9), 0, $y, 600, $y) }
$g.Dispose(); $b.Save("$out\hanky.png"); $b.Dispose()
# the clock face
$b, $g = New-Sheet 1400 1400 '#f4f3ea'; $g.TranslateTransform(700, 700)
for ($i = 0; $i -lt 60; $i++) { $s = $g.Save(); $g.RotateTransform($i * 6); if ($i % 5) { $g.DrawLine((Get-Pen '#28383a' 8), 0, -648, 0, -668) } else { $g.DrawLine((Get-Pen '#28383a' 21), 0, -606, 0, -662) }; $g.Restore($s) }
$font = New-Object Drawing.Font 'Segoe UI Semibold', 128, ([Drawing.FontStyle]::Bold), ([Drawing.GraphicsUnit]::Pixel); $fmt = New-Object Drawing.StringFormat; $fmt.Alignment = 'Center'; $fmt.LineAlignment = 'Center'; $brush = New-Object Drawing.SolidBrush ([Drawing.ColorTranslator]::FromHtml('#28383a'))
for ($i = 1; $i -le 12; $i++) { $a = $i * [math]::PI / 6; $g.DrawString("$i", $font, $brush, [float](500 * [math]::Sin($a)), [float](-500 * [math]::Cos($a) + 6), $fmt) }
$g.Dispose(); $b.Save("$out\clock.png"); $b.Dispose()
Get-ChildItem $out | % { "$($_.Name) $([math]::Round($_.Length/1kb)) KB" }
