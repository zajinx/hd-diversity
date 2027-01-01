param([ValidateSet('install','uninstall')][string]$Mode='install',[string]$GameDir='',[string]$SaveDir='',[switch]$Yes)
$ErrorActionPreference='Stop'
$Ver='1.2.1'
$here=Split-Path -Parent $MyInvocation.MyCommand.Path
$L1=[Text.Encoding]::GetEncoding(28591)
function Stop-Msg($m){Write-Host "`n$m" -ForegroundColor Red; exit 1}
function Test-Game($d){$d -and (Test-Path -LiteralPath (Join-Path $d 'EXE\Freelancer.exe')) -and (Test-Path -LiteralPath (Join-Path $d 'EXE\HDEResources.dll'))}
if(-not $GameDir){ $reg=foreach($r in 'HKCU:\Software','HKLM:\SOFTWARE','HKLM:\SOFTWARE\WOW6432Node'){ (Get-ItemProperty "$r\Microsoft\Windows\CurrentVersion\Uninstall\{F40FDCDA-3A45-4CC3-9FDA-167EE480A1E0}_is1" -ErrorAction SilentlyContinue).InstallLocation }  # HD Edition installer
  foreach($c in @((Split-Path -Parent (Split-Path -Parent $here)))+@($reg)+@((Join-Path $env:LOCALAPPDATA 'Freelancer HD Edition'),'C:\Freelancer HD Edition','D:\Freelancer HD Edition')){ if(Test-Game $c){$GameDir=$c;break} } }
while(-not (Test-Game $GameDir)){ if($Yes){Stop-Msg "Freelancer: HD Edition was not found in '$GameDir'."}; $GameDir=(Read-Host 'Type the path of your Freelancer HD Edition folder').Trim('"',' '); if(-not $GameDir){Stop-Msg 'Cancelled.'} }
$GameDir=(Resolve-Path -LiteralPath $GameDir).ProviderPath.TrimEnd('\')
if(-not $SaveDir){ $SaveDir=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\Freelancer\Accts\SinglePlayer'
  $ini=Join-Path $GameDir 'EXE\flplusplus.ini'
  if((Test-Path -LiteralPath $ini) -and ((Get-Content -LiteralPath $ini) -match '^\s*save_in_directory\s*=\s*true')){ $SaveDir=Join-Path $GameDir 'SAVE\Accts\SinglePlayer' } }
Write-Host "Game:   $GameDir`nSaves:  $SaveDir"
if(Get-Process Freelancer,FLServer -ErrorAction SilentlyContinue | Where-Object {$_.Path -and $_.Path.StartsWith($GameDir+'\','OrdinalIgnoreCase')}){Stop-Msg 'The game is running. Close it and try again.'}
$bk=Join-Path $GameDir '_HD-Diversity_backup'; $root=Split-Path -Parent $here; $files=Join-Path $root 'files'
$man=Import-Csv -Delimiter "`t" -LiteralPath (Join-Path $here 'manifest.tsv')
$map=Import-Csv -Delimiter "`t" -LiteralPath (Join-Path $here 'motoare.tsv')
$std=@(Import-Csv -Delimiter "`t" -LiteralPath (Join-Path $here 'standard.tsv')); $sid=@($std|ForEach-Object{$_.hash;$_.nick})  # the game's own scanner and tractor beam
$all=@{}; Import-Csv -Delimiter "`t" -LiteralPath (Join-Path $here 'articole.tsv') | ForEach-Object {$all[$_.hash]=$_.nick; $all[$_.nick]=$_.nick}
function Get-Sha($p){$h=[Security.Cryptography.SHA256]::Create(); $s=[IO.File]::OpenRead($p); try{[BitConverter]::ToString($h.ComputeHash($s)).Replace('-','')}finally{$s.Dispose();$h.Dispose()}}
function Get-Key($l){(($l -split ';')[0] -replace '\s+',' ').Trim().ToLowerInvariant()}
# adds the mod's lines to an .ini without touching the rest; $null if the place is not found
function Add-Lines($text,$rows){ $nl=if($text.Contains("`r`n")){"`r`n"}else{"`n"}
  $L=New-Object Collections.Generic.List[string]; foreach($x in ($text -split "`r?`n")){$L.Add($x)}
  foreach($r in $rows){ $k=@($L|ForEach-Object{Get-Key $_}); if($k -contains (Get-Key $r.linie)){continue}
    $at=@(for($i=0;$i -lt $k.Count;$i++){if($k[$i] -eq $r.ancora){$i}}); if($at.Count -ne 1){return $null}
    $L.Insert($at[0]+[int]($r.pozitie -eq 'dupa'),$r.linie) }
  $L -join $nl }
function Read-Save($p){ $b=[IO.File]::ReadAllBytes($p)
  if($b.Length -gt 4 -and $L1.GetString($b,0,4) -eq 'FLS1'){ $k=0x47,0x65,0x6E,0x65; $o=New-Object byte[] ($b.Length-4)
    for($i=0;$i -lt $o.Length;$i++){$o[$i]=$b[$i+4] -bxor ((($k[$i%4]+$i) -band 0xFF) -bor 0x80)}; $b=$o }
  $L1.GetString($b) }
function Convert-Saves([bool]$back){
  if(-not (Test-Path -LiteralPath $SaveDir)){Write-Host 'No saves to convert.';return}
  $sv=@(Get-ChildItem -LiteralPath $SaveDir -Filter *.fl); if(-not $sv.Count){Write-Host 'No saves to convert.';return}
  $dst=Join-Path $bk ('saves_'+$(if($back){'before_uninstall_'}else{'before_install_'})+(Get-Date -Format 'yyyyMMdd_HHmmss')); New-Item -ItemType Directory -Force $dst|Out-Null
  $sv|ForEach-Object{Copy-Item -LiteralPath $_.FullName $dst}
  $n=0
  foreach($f in $sv){ $t=Read-Save $f.FullName; $o=$t
    if(-not $back){ foreach($m in $map){ $t=[regex]::Replace($t,"(?mi)^(\s*equip\s*=\s*)(?:$($m.old_hash)|$($m.old_nick))[ \t]*(?:,[ \t]*(,)|(?=\r?$))","`${1}$($m.new_hash), $($m.hp)`${2}") } }
    else{ $s=[regex]::Match($t,'(?mi)^\s*ship_archetype\s*=\s*([^\s,]+)').Groups[1].Value
      $st=@($map|Where-Object{$_.ship_hash -eq $s -or $_.ship_nick -eq $s}); $cut=$false; $nl=if($t.Contains("`r`n")){"`r`n"}else{"`n"}
      $eq=@{}; [regex]::Matches($t,'(?mi)^\s*equip\s*=\s*([^\s,]+)')|ForEach-Object{$eq[$_.Groups[1].Value]=1}
      $lines=foreach($l in ($t -split "`r?`n")){ $q=[regex]::Match($l,'(?i)^\s*(equip|cargo)\s*=\s*([^\s,]+)'); $w=$q.Groups[1].Value; $i=$q.Groups[2].Value
        if($q.Success -and $all.ContainsKey($i)){ $cut=$true  # a mod engine or powerplant leaves its place to the ship's standard one
          $e=@($st|Where-Object{$w -eq 'equip' -and $l -match ",\s*$($_.hp)\s*," -and -not $eq[$_.old_hash] -and -not $eq[$_.old_nick]}); if($e.Count){ $eq[$e[0].old_hash]=1; "equip = $($e[0].old_hash), , 1" } }
        elseif($w -eq 'cargo' -and $sid -contains $i){ $cut=$true } else { $l } }
      $add=@(if($s){ $st|Where-Object{-not $eq[$_.old_hash] -and -not $eq[$_.old_nick]}|ForEach-Object{"equip = $($_.old_hash), , 1"}; $std|Where-Object{-not $eq[$_.hash] -and -not $eq[$_.nick]}|ForEach-Object{"equip = $($_.hash), , 1"} })
      if($cut -or $add.Count){ $r=New-Object Collections.Generic.List[string]
        foreach($l in $lines){$r.Add($l); if($add.Count -and $l -match '^\s*ship_archetype\s*='){$add|ForEach-Object{$r.Add($_)}; $add=@()}}; $t=$r -join $nl } }
    if($t -cne $o){ try{[IO.File]::WriteAllBytes($f.FullName,$L1.GetBytes($t))}catch{
        Stop-Msg "Could not write the save $($f.FullName)`n$($_.Exception.GetBaseException().Message)`nCopies of all saves are in $dst`nWhat to do: $(if($back){'make the file writable and run Uninstall.bat again.'}else{'run Uninstall.bat, make the file writable, then run Install.bat again.'})" }
      $n++ } }
  Write-Host "Saves converted: $n of $($sv.Count). Backup copies: $dst" }

if($Mode -eq 'install'){
  if(Test-Path -LiteralPath (Join-Path $bk 'instalat.txt')){Stop-Msg 'HD-Diversity is already installed. Run Uninstall.bat first.'}
  if(-not $Yes -and (Read-Host 'Install HD-Diversity into this game? (y/n)') -notmatch '^[yY]'){Stop-Msg 'Cancelled, nothing was changed.'}
  $ini=@{}; $lin=@(Import-Csv -Delimiter '|' -LiteralPath (Join-Path $here 'linii.txt'))
  foreach($m in ($man|Where-Object{$_.tip -eq 'linii'})){ $src=Join-Path $GameDir $m.path; $t=$null
    if(Test-Path -LiteralPath $src){ $t=Add-Lines ($L1.GetString([IO.File]::ReadAllBytes($src))) @($lin|Where-Object{$_.path -eq $m.path}) }
    if($t -and $m.path -like '*freelancer.ini'){ $sec=''; $dll=@(foreach($x in ($t -split "`r?`n")){ $k=Get-Key $x; if($k.StartsWith('[')){$sec=$k}elseif($sec -eq '[resources]' -and $k.StartsWith('dll = ')){$k} })
      if([array]::IndexOf($dll,'dll = hddresources.dll') -ne 7){$t=$null} }  # text numbers depend on the position of the DLL
    if(-not $t){Stop-Msg "$($m.path) does not look like the one from HD Edition 0.8, probably because of another mod. Nothing was changed."}
    $ini[$m.path]=$t }
  $bad=@($man|Where-Object{$_.tip -ne 'linii' -and $_.original -and (-not (Test-Path -LiteralPath (Join-Path $GameDir $_.path)) -or (Get-Sha (Join-Path $GameDir $_.path)) -ne $_.original)})
  if($bad.Count){ Write-Host "`nWarning: these files differ from the HD Edition version this mod was made for:" -ForegroundColor Yellow; $bad|ForEach-Object{Write-Host "  $($_.path)"}
    Write-Host 'Installing replaces them (the originals are kept in the backup), but other mods or options inside them will be lost.'
    if(-not $Yes -and (Read-Host 'Continue? (y/n)') -notmatch '^[yY]'){Stop-Msg 'Cancelled, nothing was changed.'} }
  foreach($m in $man){ $src=Join-Path $GameDir $m.path; if($m.original -and (Test-Path -LiteralPath $src)){ $d=Join-Path $bk ('original\'+$m.path); New-Item -ItemType Directory -Force (Split-Path $d)|Out-Null; Copy-Item -LiteralPath $src $d -Force } }
  New-Item -ItemType Directory -Force $bk|Out-Null; Set-Content -LiteralPath (Join-Path $bk 'instalat.txt') @((Get-Date -Format s),"version=$Ver")
  foreach($m in $man){ $g=Join-Path $GameDir $m.path
    if($ini.ContainsKey($m.path)){[IO.File]::WriteAllBytes($g,$L1.GetBytes($ini[$m.path]))}else{Copy-Item -LiteralPath (Join-Path $files $m.path) $g -Force} }
  Convert-Saves $false
  Write-Host "`nHD-Diversity has been installed." -ForegroundColor Green
}else{
  if(-not (Test-Path -LiteralPath (Join-Path $bk 'instalat.txt'))){Stop-Msg 'HD-Diversity does not seem to be installed here.'}
  $iv=[regex]::Match([IO.File]::ReadAllText((Join-Path $bk 'instalat.txt')),'(?mi)^\s*version\s*=\s*([\d.]+)\s*$').Groups[1].Value  # 1.0 and 1.1 wrote only the date
  if($iv -and [version]($iv -replace '^\d+$','$0.0') -gt [version]$Ver){Stop-Msg "This game has HD-Diversity $iv installed, which is newer than this uninstaller ($Ver). Use the Uninstall.bat that came with version $iv. Nothing was changed."}
  Convert-Saves $true
  foreach($m in $man){ $o=Join-Path $bk ('original\'+$m.path); $g=Join-Path $GameDir $m.path
    if(Test-Path -LiteralPath $o){Copy-Item -LiteralPath $o $g -Force}elseif(-not $m.original -and (Test-Path -LiteralPath $g)){Remove-Item -LiteralPath $g -Force} }
  Remove-Item -LiteralPath (Join-Path $bk 'instalat.txt')
  Write-Host "`nHD-Diversity has been uninstalled. Backups stay in $bk" -ForegroundColor Green
}
