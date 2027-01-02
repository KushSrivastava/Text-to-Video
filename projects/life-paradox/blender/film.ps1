# The hospital, Aarav's morning and the tea stall (0:00 to 5:00) as one film: renders every shot, puts room and people together, adds words, title and sound.
# Can be stopped at any time; started again, it goes on where it was. Only one Blender works at a time.
# Preview: .\film.ps1 -work <folder> -out <file.mp4> -size 40 -samples 6 -every 2 -roomsize 60 -height 540
# Final:   .\film.ps1 -work <folder> -out <file.mp4>
param([string]$work, [string]$out, [int]$size = 100, [int]$samples = 12, [int]$every = 1, [int]$roomsize = 125, [int]$height = 1080,
      [string[]]$shots = @(), [switch]$only, [string]$sound = "$PSScriptRoot\sound-300.wav")
$here = $PSScriptRoot; $root = Split-Path (Split-Path (Split-Path $here)); $draft = "$root\00Videos\life-paradox-draft.mp4"
$env:PYTHONDONTWRITEBYTECODE = '1'; $env:PATH = "$root\tools\ffmpeg\bin;$env:PATH"; $inv = [Globalization.CultureInfo]::InvariantCulture
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'; $wide = [int]($height * 16 / 9); $rate = 24 / $every; $all = [Diagnostics.Stopwatch]::StartNew()
$list = (Get-Content "$root\projects\life-paradox\shots.json" -Raw | ConvertFrom-Json).shots
# after the title: seconds of every shot (Aarav's room 1:40, his way out 2:00, the tea stall 3:11)
$after = [ordered]@{ s13 = 6; s14 = 8; s15 = 2; s15b = 4; s16 = 9; s17 = 11; s18 = 11; s19 = 3; s19b = 4; s20 = 8; s21 = 9; s22 = 9; s23 = 7
  s24 = 9; s25 = 5; s26 = 10; s27 = 4; s27b = 5; s28 = 5; s29 = 9; s30 = 8; s30b = 6; s31 = 10; s32 = 5; s32b = 5; s33 = 6; s34 = 9; s35 = 6; s36 = 7 }
if (-not $shots) { $shots = @($list | ? id -ne 's12' | % id) + @($after.Keys) }
# shot: from, to, words, and again from, to, words (the same as in the approved shot list)
$dots = [string][char]0x2026
$words = @{ s03 = @(4.7, 7.73, "I$([char]0x2019)m sorry. We did everything we could."); s05 = @(2.3, 4.34, 'Ye unka samaan hai, sir.'); s09 = @(3.6, 6.03, "Main sochta raha$dots kal kar lenge.")
  s22 = @(2.9, 5.5, 'Chal bhai. Aaj kuch toh achha kar le.')
  s26 = @(3.0, 5.0, 'Pichhle do saal mein tera LinkedIn', 5.0, 7.3, 'zyada update hua hai, career kam.')
  s27 = @(0.7, 2.2, 'Tu dost hai ya HR?'); s27b = @(0.8, 2.9, 'Dono. Bas salary nahi milti.')
  s29 = @(1.95, 6.1, "Waise$dots woh freelance design project approve ho gaya.")
  s30 = @(0.5, 3.0, 'Kya baat hai! Mubarak ho, bhai.', 4.65, 6.55, 'Yahan toh ek interview call nahi aa rahi.', 6.55, 8.0, 'Kal bhi teen jagah apply kiya.'); s30b = @(0, 0.6, 'Kal bhi teen jagah apply kiya.')
  s31 = @(1.7, 4.4, 'Kal properly mil. Important baat hai.', 5.0, 6.2, 'Haan bhai, pakka.')
  s32 = @(2.3, 3.9, 'Pakka matlab sach mein?'); s32b = @(2.0, 3.1, 'Kasam se.'); s34 = @(0.7, 2.3, 'Bhaiya, do chai!') }
New-Item -ItemType Directory -Force $work | Out-Null
function N($v) { ([double]$v).ToString('0.######', $inv) }
foreach ($q in $shots) {
  $no = [int]($q -replace '\D'); $sec = if ($after.Contains($q)) { $after[$q] } else { ($list | ? id -eq $q).sec }
  $w = "$work\$q"; $clip = "$w\clip.mp4"; $last = $sec * 24 - 1; $count = [math]::Ceiling($sec * 24 / $every)
  if (Test-Path $clip) { "$q was ready"; continue }
  New-Item -ItemType Directory -Force $w | Out-Null; $sw = [Diagnostics.Stopwatch]::StartNew()
  $set = if ($no -ge 24) { 'stall' } elseif ($no -ge 13) { 'flat' } else { 'corridor' }; $tint = if ($no -ge 13) { 'rr=1.0:gg=0.99:bb=0.97' } else { 'rr=0.95:gg=0.99:bb=0.965' }
  if (Test-Path "$w\room.png") { $file = "$w\shot.blend"; $jobs = @() } else { $file = "$here\$set.blend"; $jobs = @('build', 'room') }
  if ($no -ge 16 -and $jobs) {   # saved and opened again before the room is painted: only then all lamps count
    & $b -b --factory-startup --gpu-backend vulkan $file --python-exit-code 1 --python "$here\film.py" -- $q $work build *> "$w\build.txt"
    if ($LASTEXITCODE) { "$q STOPPED while building"; Get-Content "$w\build.txt" | Select-String 'Error|\.py", line' | Select-Object -Last 6 | % Line; exit 1 }
    $file = "$w\shot.blend"; $jobs = @('room')
  }
  & $b -b --factory-startup --gpu-backend vulkan $file --python-exit-code 1 --python "$here\film.py" -- $q $work @jobs "film=0-$last" "every=$every" "size=$size" "samples=$samples" "room=$roomsize" *> "$w\log.txt"
  $code = $LASTEXITCODE; $have = @(Get-ChildItem $w -Filter 'p*.png').Count
  if ($code -or $have -ne $count) { "$q STOPPED: exit $code, $have of $count pictures"; Get-Content "$w\log.txt" | Select-String 'Error|\.py", line' | Select-Object -Last 6 | % Line; exit 1 }
  $j = Get-Content "$w\shot.json" -Raw | ConvertFrom-Json
  $lines = @(0..($count - 1) | % { "file 'p{0:d4}.png'`nduration {1}" -f ($_ * $every), (N (1 / $rate)) }); [IO.File]::WriteAllText("$w\list.txt", ($lines -join "`n") + "`n")
  # the camera comes closer: the large room picture is sampled a little tighter in every picture
  $z = N $j.push[0]; $v = N $j.push[1]; $r = "($z/($z+$v*on/$rate))"; $x0 = "W*$(N ($j.push[2] / 1280))*(1-$r)"; $y0 = "H*$(N ($j.push[3] / 720))*(1-$r)"
  $p = "perspective=x0='$x0':y0='$y0':x1='$x0+W*$r':y1='$y0':x2='$x0':y2='$y0+H*$r':x3='$x0+W*$r':y3='$y0+H*$r':interpolation=cubic:sense=source:eval=frame"
  $blur = if ($j.blur) { ",gblur=sigma=$(N ($j.blur * 1.5 * $wide / 1920))" } else { '' }
  $in = @('-loop', '1', '-framerate', "$rate", '-i', "$w\room.png", '-f', 'concat', '-safe', '0', '-i', "$w\list.txt"); $lamp = '[0]format=gbrp[a];'
  if (Test-Path "$w\room-dim.png") {   # the lamp that flickers
    $on = (@($j.dim | % { "between(t,$(N $_[0]),$(N ($_[0] + $_[1] - 0.001)))" }) -join '+')
    $in += @('-loop', '1', '-framerate', "$rate", '-i', "$w\room-dim.png"); $lamp = "[0]format=gbrp[a0];[2]format=gbrp[a1];[a0][a1]overlay=format=gbrp:enable='$on'[a];"
  }
  $say = ''
  $s = $words[$q]; $k = $height / 1080
  for ($i = 0; $s -and $i -lt $s.Count; $i += 3) {
    [IO.File]::WriteAllText("$w\words-$i.txt", $s[$i + 2])
    $say += ",drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':textfile='$($w.Replace('\', '/').Replace(':', '\:'))/words-$i.txt':x=(w-tw)/2:y=$(N (966 * $k)):fontsize=$(N (50 * $k)):fontcolor=white:borderw=$(N ([math]::Max(2, 6 * $k))):bordercolor=0x101514:enable='gte(t,$(N $s[$i]))*lt(t,$(N $s[$i + 1]))'"
  }
  $fc = "$lamp[a]$p,scale=${wide}:${height}:flags=lanczos,setsar=1$blur[r];[1]fps=$rate,format=gbrap,scale=${wide}:${height}:flags=lanczos,setsar=1,colorchannelmixer=${tint}[p];[r][p]overlay=format=gbrp,vignette=PI/6.5$say,format=yuv420p[v]"
  ffmpeg -y -v error @in -filter_complex $fc -map '[v]' -frames:v $count -r $rate -c:v libx264 -crf 12 -preset medium "$w\part.mp4"
  if ($LASTEXITCODE) { "$q STOPPED: putting the layers together failed"; exit 1 }
  Move-Item "$w\part.mp4" $clip -Force
  "$q done: $count pictures, $([math]::Round($sw.Elapsed.TotalSeconds)) s"
}
if ($only) { return }
# the hospital, the title (shot 12, from the drawn draft), the rest
$first = @($list | ? { $_.id -ne 's12' } | % id); $order = $first + @($after.Keys); $n = $order.Count; $in = @($order | % { '-i'; "$work\$_\clip.mp4" })
$fc = "[${n}:v]trim=start=95:end=100,setpts=PTS-STARTPTS,fps=$rate,scale=${wide}:${height}:flags=lanczos,setsar=1,format=yuv420p[t];" + (-join (0..($first.Count - 1) | % { "[$_]" })) + '[t]' + (-join ($first.Count..($n - 1) | % { "[$_]" })) + "concat=n=$($n + 1):v=1:a=0[v]"
ffmpeg -y -v error @in -i $draft -i $sound -filter_complex $fc -map '[v]' -map "$($n + 1):a" -c:a aac -b:a 192k -r 24 -c:v libx264 -crf 17 -preset medium -t 300 -movflags +faststart $out
"film exit $LASTEXITCODE, $([math]::Round($all.Elapsed.TotalMinutes, 1)) min"; ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration,nb_frames -of csv=p=0 $out
