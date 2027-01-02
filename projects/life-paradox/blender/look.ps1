# Test pictures of a shot: stage it, paint the room, render some moments, put both layers together.
# .\look.ps1 -shot s04 -at 0,2,4.5 [-room] [-size 50] [-samples 12] [-cut 'w:h:x:y'] [-cols 3] [-nobuild]
param([string]$shot, [double[]]$at, [switch]$room, [switch]$nobuild, [switch]$join, [int]$size = 50, [int]$samples = 12, [int]$roomsize = 60, [string]$cut = '', [int]$cols = 3, [string]$name = '', [string]$work = "$env:TEMP\life-paradox")
$here = $PSScriptRoot; $root = Split-Path (Split-Path (Split-Path $here)); $env:PYTHONDONTWRITEBYTECODE = '1'; $env:PATH = "$root\tools\ffmpeg\bin;$env:PATH"; $inv = [Globalization.CultureInfo]::InvariantCulture
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'; $w = "$work\$shot"; if (-not $name) { $name = $shot }
New-Item -ItemType Directory -Force $w | Out-Null
$f = @($at | % { [int][math]::Round($_ * 24) }); $sw = [Diagnostics.Stopwatch]::StartNew()
$no = [int]($shot -replace '\D'); $set = if ($no -ge 24) { 'stall' } elseif ($no -ge 13) { 'flat' } else { 'corridor' }; $file = if ($nobuild) { "$w\shot.blend" } else { "$here\$set.blend" }; $tint = if ($no -ge 13) { 'rr=1.0:gg=0.99:bb=0.97' } else { 'rr=0.95:gg=0.99:bb=0.965' }; $jobs = @(); if (-not $nobuild) { $jobs += 'build' }; if ($room) { $jobs += 'room' }
if (-not $join) {
$f | % { Remove-Item ("$w\p{0:d4}.png" -f $_) -ErrorAction SilentlyContinue -Confirm:$false }
# from shot 16 on the shot is saved and opened again before the room is painted: only then all lamps count
if ($no -ge 16 -and -not $nobuild) {
  & $b -b --factory-startup --gpu-backend vulkan $file --python-exit-code 1 --python "$here\film.py" -- $shot $work build *> "$w\log.txt"
  if ($LASTEXITCODE -ne 0) { "$shot exit $LASTEXITCODE"; Get-Content "$w\log.txt" | Select-String 'Error|\.py", line|RESULT' | Select-Object -Last 10 | % Line; return }
  $file = "$w\shot.blend"; $jobs = @($jobs | ? { $_ -ne 'build' })
}
& $b -b --factory-startup --gpu-backend vulkan $file --python-exit-code 1 --python "$here\film.py" -- $shot $work @jobs "still=$($f -join ',')" "size=$size" "samples=$samples" "room=$roomsize" *> "$w\log.txt"
"$shot exit $LASTEXITCODE, $([math]::Round($sw.Elapsed.TotalSeconds)) s"
if ($LASTEXITCODE -ne 0) { Get-Content "$w\log.txt" | Select-String 'Error|\.py", line|RESULT' | Select-Object -Last 10 | % Line; return }
}
$j = Get-Content "$w\shot.json" -Raw | ConvertFrom-Json; $n = $f.Count; $in = @(); $fc = @(); $i = 0
foreach ($q in $f) {
  $t = $q / 24; $z = ($j.push[0] + $j.push[1] * $t) / $j.push[0]; $k = (1 / $z).ToString($inv); $x = ($j.push[2] / 1280 * (1 - 1 / $z)).ToString($inv); $y = ($j.push[3] / 720 * (1 - 1 / $z)).ToString($inv)
  $off = @($j.dim | ? { $_ -and $t -ge $_[0] -and $t -lt $_[0] + $_[1] }).Count -gt 0; $plate = if ($off) { "$w\room-dim.png" } else { "$w\room.png" }
  $in += @('-i', $plate, '-i', ("$w\p{0:d4}.png" -f $q)); $blur = if ($j.blur) { ",gblur=sigma=$(($j.blur * 1.5 * $size / 100).ToString($inv))" } else { '' }
  $W2 = [int](1920 * $size / 100); $H2 = [int](1080 * $size / 100)
  $fc += "[$($i*2)]format=gbrp,crop=iw*${k}:ih*${k}:iw*${x}:ih*${y},scale=${W2}:${H2}:flags=bicubic,setsar=1$blur[r$i];[$($i*2+1)]format=gbrap,colorchannelmixer=$tint[p$i];[r$i][p$i]overlay=format=gbrp,vignette=PI/6.5$(if($cut){",crop=$cut"}),drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='$shot  $([math]::Round($t,2))':x=8:y=6:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.5[o$i]"; $i++
}
$rows = [math]::Ceiling($n / $cols); $fc += (-join (0..($n - 1) | % { "[o$_]" })) + "concat=n=${n}:v=1:a=0,tile=${cols}x${rows}"
if ($n -eq 1) { $fc[-1] = '[o0]null' }
ffmpeg -y -v error @in -filter_complex ($fc -join ';') -frames:v 1 -q:v 2 "$work\$name.jpg"; "picture exit $LASTEXITCODE, $([math]::Round($sw.Elapsed.TotalSeconds)) s"
