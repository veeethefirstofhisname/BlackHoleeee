# Tries setup_pc.ps1 without a Windows PC: the installers, Git, the compiler and Unreal are played by small functions that leave behind what the real ones would leave.
#   pwsh -NoProfile -File test/dry_pc.ps1
param([string]$Out = (Join-Path ([IO.Path]::GetTempPath()) 'glacier-line-pc'))
$ErrorActionPreference = 'Stop'; $script:Bad = 0; $script:All = 0
function Check([bool]$Ok, [string]$Text) { $script:All++; if (-not $Ok) { $script:Bad++; Write-Host "WRONG  $Text" -ForegroundColor Red } }
if (Test-Path $Out) { Remove-Item -Recurse -Force $Out }
$c = Join-Path $Out 'C'; foreach ($d in 'Windows/System32', 'Program Files', 'Program Files (x86)', 'ProgramData', 'Local') { New-Item -ItemType Directory -Force -Path (Join-Path $c $d) | Out-Null }
$env:SystemRoot = "$c/Windows"; $env:ProgramFiles = "$c/Program Files"; ${env:ProgramFiles(x86)} = "$c/Program Files (x86)"; $env:ProgramData = "$c/ProgramData"; $env:LOCALAPPDATA = "$c/Local"; $env:TEMP = "$Out"
$top = Split-Path $PSScriptRoot -Parent
. (Join-Path $top 'setup_pc.ps1') -Steps none -Where "$c/GlacierLine"
$script:Calls = @(); $script:Clock = 0; $script:Sick = @{}
function New-Thing([string]$Path, [string]$Text = 'x') { New-Item -ItemType Directory -Force -Path (Split-Path $Path) | Out-Null; Set-Content -LiteralPath $Path -Value $Text }
function Get-CimInstance([string]$Class) { switch ($Class) { 'Win32_OperatingSystem' { [pscustomobject]@{Caption = 'Microsoft Windows 11 Pro'; TotalVisibleMemorySize = 64 * 1MB; ProductType = $(if ($script:Sick.server) { 3 } else { 1 }) } } 'Win32_Processor' { [pscustomobject]@{Name = 'AMD EPYC 7R32 '; NumberOfLogicalProcessors = 16 } } 'Win32_VideoController' { [pscustomobject]@{Name = 'NVIDIA A10G'; DriverVersion = '32.0.15.7283' } } } }
function Get-PSDrive { [pscustomobject]@{Root = "$c/"; Free = 250GB } }
function Is-Admin { return $false }
function Free-Space { if ($null -ne $script:Sick.free) { return $script:Sick.free }; return 250 }
function Set-Clipboard([string]$Value) { $script:Clip = $Value }
function Start-Sleep([int]$Seconds) { $script:Clock += $Seconds; if ($script:Sick.engine -and $script:Clock -ge 60) { Give-Engine '5.9' } }
function Invoke-RestMethod { [pscustomobject]@{assets = @([pscustomobject]@{name = 'Git-2.52.0-32-bit.exe'; browser_download_url = 'wrong' }, [pscustomobject]@{name = 'Git-2.52.0-64-bit.exe'; browser_download_url = 'https://github.com/x/Git-2.52.0-64-bit.exe' }) } }
function Fetch([string]$Url, [string]$To, [string]$Signer = '') { $script:Calls += "fetch $Url"; if ($script:Sick.fetch -and $Url -match $script:Sick.fetch) { throw "could not fetch $Url" }; New-Thing $To; Check ($Signer -ne '') "a program without a look at who signed it: $Url" }
function Give-Engine([string]$V, [switch]$Half) {
    $e = "$c/Program Files/Epic Games/UE_$V"; foreach ($f in 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe', 'Engine/Binaries/Win64/UnrealEditor.exe', 'Engine/Build/BatchFiles/Build.bat') { New-Thing "$e/$f" }; $n = $V.Split('.'); New-Thing "$e/Engine/Build/Build.version" "{`"MajorVersion`": $($n[0]), `"MinorVersion`": $($n[1]), `"PatchVersion`": 0}"
    if ($Half) { New-Item -ItemType Directory -Force -Path "$e/.egstore/bps" | Out-Null } else { if (Test-Path "$e/.egstore") { Remove-Item -Recurse -Force "$e/.egstore" }; New-Thing "$c/ProgramData/Epic/UnrealEngineLauncher/LauncherInstalled.dat" (ConvertTo-Json @{InstallationList = @(@{AppName = "UE_$V"; InstallLocation = $e }) }) }
}
function Start-Process([string]$FilePath, $ArgumentList = '', [string]$Verb = '', [switch]$Wait, [switch]$PassThru) {
    $script:Calls += "start $(($FilePath -replace '.*[\\/]')) $ArgumentList"; $code = 0
    if ($FilePath -match 'git\.exe$') { New-Thing "$c/Local/Programs/Git/cmd/git.exe" }
    elseif ($FilePath -match 'vs_BuildTools') { $script:Vs = $true; $code = 3010; New-Thing "${env:ProgramFiles(x86)}/Windows Kits/10/Include/10.0.26100.0/um/windows.h" }
    elseif ($FilePath -match 'powershell' -and $Verb -eq 'RunAs' -and $ArgumentList -match 'Server-Media-Foundation' -and $script:Sick.server -ne 'no') { New-Thing "$c/Windows/System32/mfplat.dll" }
    elseif ($FilePath -match 'msiexec') { New-Thing "${env:ProgramFiles(x86)}/Epic Games/Launcher/Portal/Binaries/Win64/EpicGamesLauncher.exe" }
    if ($PassThru) { return [pscustomobject]@{ExitCode = $code } }
}
function Find-Compiler { if ($script:Vs) { return 'C:\BuildTools, MSVC 14.44.35207' }; return '' }
function Run([string]$Line, [string]$File = '', [scriptblock]$Show = $null) {
    $script:Calls += "run $($Line -replace [regex]::Escape($c), 'C:')"; $o = @(); $code = 0
    if ($Line -match 'clone') { New-Thing "$($script:Game)/.git/config" }
    elseif ($Line -match 'sparse-checkout') { New-Item -ItemType Directory -Force -Path (Split-Path $script:Project) | Out-Null; Copy-Item (Join-Path $top 'GlacierLine.uproject') $script:Project }
    elseif ($Line -match 'RunUAT.bat') { if ($script:Sick.pack) { $o = 'LogCook: Error: something could not be cooked', 'AutomationTool exiting with ExitCode=25 (Error_UnknownCookFailure)', 'BUILD FAILED'; $code = 25 } else { $o = '********** COOK COMMAND STARTED **********', 'LogCook: Display: Cooked packages 3000 Packages Remain 12 Total 3012', 'BUILD SUCCESSFUL'; New-Thing "$c/GlacierLine/finished/Windows/GlacierLine.exe" } }
    elseif ($Line -match 'Build.bat') { if ($script:Sick.build) { $o = 'Using Visual Studio 2022 14.44.35207 toolchain', 'GlSky.cpp(12): error C2039: no such thing', 'Result: Failed (OtherCompilationError)'; $code = 6 } else { $o = '[1/20] Compile GlCore.cpp', 'Result: Succeeded' } }
    elseif ($Line -match 'UnrealEditor-Cmd') { $script:Starts++; $s = Join-Path (Split-Path $script:Project) 'Saved/gl_stamps.json'; if ($script:Starts -le $script:Sick.memory) { New-Thing $s ('x' * 100 * $script:Starts); $o = 'LogPython: Glacier Line: models 40 %', 'LogTemp: something else', 'LogPython: GLACIER LINE NOT READY: the memory of the computer is full. Start the same command again' } elseif ($script:Sick.never) { New-Thing $s 'always the same'; $o = , 'LogPython: GLACIER LINE NOT READY: 3 of 169 pictures' } else { $o = , 'LogPython: GLACIER LINE READY: 2788 models' } }
    foreach ($l in $o) { if ($null -eq $Show -or (& $Show $l)) { Say "    $l" } }; if ($File) { New-Item -ItemType Directory -Force -Path (Split-Path $File) | Out-Null; Set-Content -LiteralPath $File -Value ($o -join "`n") -NoNewline }; return $code
}
function Go([string[]]$What = @('all')) { $script:Calls = @(); $script:Starts = 0; $script:Clock = 0; $script:Steps = $What; return [bool]@(Start-All)[-1] }

Write-Host '--- an empty PC'; $script:Sick = @{engine = $true; memory = 3 }
Check (Go) 'everything goes through on an empty PC'
Check (($script:Calls | Where-Object { $_ -match '^start' }).Count -eq 5) "git, build tools, launcher, its window and the editor are started: $($script:Calls -match '^start' -join ' | ')"
Check ($script:Clock -ge 60) 'it waited for the engine'; Check ($script:Starts -eq 4) "Unreal was started $($script:Starts) times: three times the memory was full"
Check (@($script:Calls -match 'Build\.bat" GlacierLineEditor Win64 Development -Project="C:').Count -eq 1) 'the line for the build'; Check (@($script:Calls -match '-script="gl_setup\.py all" -AllowCommandletRendering').Count -eq 4) 'the line for the making'
Check (@($script:Calls -match 'windows|Windows11SDK\.26100').Count -ge 1) 'the Windows SDK is asked for'
$d = Get-Content "$c/GlacierLine/setup.json" -Raw | ConvertFrom-Json; Check ($d.make -eq 'ready' -and $d.look -match '64 GB') "state: $($d.make), $($d.look)"
Write-Host '--- once more: only news, build and look'; $script:Sick = @{ }; Check (Go) 'the second time'; Check (@($script:Calls -match '^fetch').Count -eq 0 -and @($script:Calls -match 'pull --ff-only').Count -eq 1 -and @($script:Calls -match ' clone ').Count -eq 0) "nothing is installed again: $($script:Calls -join ' | ')"
Write-Host '--- the compiler finds a mistake'; $script:Sick = @{build = $true }; Check (-not (Go)) 'it stops'; Check ($script:Starts -eq 0) 'nothing is made with a broken program'; Check ((Get-Content "$c/GlacierLine/setup.log" -Raw) -match 'error C2039') 'the mistake is shown'; Check ($script:Clip -match 'GlSky\.cpp\(12\): error C2039' -and $script:Clip -match "stopped at the step 'build'" -and $script:Clip.Length -lt 17000) 'it lies ready to be pasted into the chat'; Check ((Get-Content "$c/GlacierLine/report.txt" -Raw) -match 'C2039') 'and in report.txt'
Write-Host '--- pictures that never come'; $script:Sick = @{never = $true }; Check (-not (Go 'make')) 'it stops'; Check ($script:Starts -le 3) "not for ever: $($script:Starts) starts"; Check ($script:Clip -match "stopped at the step 'make'" -and $script:Clip -match 'NOT READY') 'the report about the making'
Write-Host '--- no internet for the tools'; $script:Vs = $false; $script:Sick = @{fetch = 'vs_BuildTools' }; Check (-not (Go 'compiler,engine')) 'it stops'; Check (@($script:Calls -match 'UnrealEditor').Count -eq 0) 'and does not go on'; $script:Vs = $true
Write-Host '--- Windows Server'; $script:Sick = @{ }; Check (Go 'look') 'an ordinary Windows'; Check ($script:Calls.Count -eq 0) 'nothing is added to an ordinary Windows'
$script:Sick = @{server = 'no' }; Check (Go 'look') 'nobody pressed Yes: it goes on all the same'; Check ((Get-Content "$c/GlacierLine/setup.log" -Raw) -match 'mfplat\.dll is missing') 'and says what to do'
$script:Sick = @{server = 'yes' }; Check (Go 'look') 'with Yes'; Check (@($script:Calls -match 'Server-Media-Foundation').Count -eq 1) 'the media part is added'; Check (Go 'look') 'once more'; Check ($script:Calls.Count -eq 0) 'only once'
Write-Host '--- the game without the editor, and the finished program'; $script:Sick = @{ }; Check (Go 'play') 'it starts'; Check (@($script:Calls -match '^start UnrealEditor\.exe .*GlacierLine\.uproject. -game').Count -eq 1) "as a game: $($script:Calls -join ' | ')"
Check (Go 'pack') 'the program is made'; Check (@($script:Calls -match 'RunUAT\.bat. BuildCookRun -project=.C:.*-clientconfig=Development .*-archivedirectory=').Count -eq 1) "the line for it: $($script:Calls -join ' | ')"; $script:FinalAsked = $true; Check (Go 'pack') 'the last one'; Check (@($script:Calls -match 'clientconfig=Shipping').Count -eq 1) 'without a log'; $script:FinalAsked = $false
$script:Sick = @{pack = $true }; Remove-Item -Recurse -Force "$c/GlacierLine/finished"; Check (-not (Go 'pack')) 'it stops'; Check ($script:Clip -match 'could not be cooked' -and $script:Clip -match "stopped at the step 'pack'") 'and the report says why'; $script:Sick = @{free = 12 }; Check (-not (Go 'pack')) 'not on a full disk'; Check (@($script:Calls -match 'RunUAT').Count -eq 0) 'it does not even begin'; $script:Sick = @{ }; Check (Go 'all') 'all'; Check (@($script:Calls -match 'RunUAT|-game').Count -eq 0) 'never by themselves'
Write-Host '--- the numbers for friends'; $script:Sick = @{ }; $k = Join-Path (Split-Path $script:Project) 'Content/Data/friends.json'; $r = Join-Path (Split-Path $script:Project) 'Source/GlacierLine/GlacierLine.Build.cs'; New-Thing $r; $old = (Get-Date).AddDays(-3); (Get-Item $r).LastWriteTime = $old
Check (Go 'build') 'built without them'; Check ((Get-Item $r).LastWriteTime -eq $old) 'the rules of the build are left alone'; New-Thing $k '{}'; Check (Go 'build') 'built with them'; Check ((Get-Item $r).LastWriteTime -gt $old) 'the rules of the build are read again'
(Get-Item $r).LastWriteTime = $old; Check (Go 'build') 'once more'; Check ((Get-Item $r).LastWriteTime -eq $old) 'nothing new, nothing touched'; Remove-Item $k; Check (Go 'build') 'without them again'; Check ((Get-Item $r).LastWriteTime -gt $old) 'the rules of the build are read again'; Check (-not ((Get-Content "$c/GlacierLine/setup.json" -Raw) -match 'secret')) 'no number in the notes'
Write-Host '--- a step that does not exist'; Check (-not (Go 'cook')) 'it says so'
Write-Host '--- an older Unreal'; Remove-Item -Recurse -Force "$c/Program Files/Epic Games"; Remove-Item -Force "$c/ProgramData/Epic/UnrealEngineLauncher/LauncherInstalled.dat"; Give-Engine '5.7'; Check ((Find-Engine) -eq '' -and (Find-Engine -Any) -match 'UE_5\.7') 'is not taken without asking'
$script:AnyEngineAsked = $true; Check (Go 'game,build') 'is taken if it is wanted'; Check ((Get-Content $script:Project -Raw) -match '"EngineAssociation": "5\.7"') 'the project asks for the version that is there'; $script:AnyEngineAsked = $false
$script:Sick = @{free = 15 }; Check (Go 'engine,game,build') 'is taken by itself where a second one has no room'; Check ((Get-Content $script:Log -Raw) -match 'no room for Unreal 5\.9, but Unreal 5\.7') 'and says so'; Remove-Item -Recurse -Force (Join-Path (Split-Path $script:Project) 'Saved') -ErrorAction SilentlyContinue; Check (-not (Go 'make')) 'making everything does not begin on a full disk'; Check ($script:Clip -match 'only 15 GB are free, and about 60 GB are needed for making everything') 'and the report says why'; Check ($script:Starts -eq 0) 'Unreal was not started for nothing'
$script:Vs = $false; $script:Sick = @{free = 5 }; Check (-not (Go 'compiler')) 'no build tools on a full disk'; Check (@($script:Calls -match 'vs_BuildTools').Count -eq 0) 'they are not even fetched'; $script:Vs = $true; $script:Sick = @{ }; $script:AnyEngine = $false
Write-Host '--- the launcher is still working'; Give-Engine '5.9' -Half; Check ((Find-Engine) -eq '') 'half an engine is not used'; Give-Engine '5.9'; Check ((Find-Engine) -match 'UE_5\.9') 'now it is there'
Write-Host '--- the reading of a program: every line, its exit code, and no waiting for helpers that it leaves behind'
if (Test-Path /bin/sh) {
    $text = [regex]::Match((Get-Content (Join-Path $top 'setup_pc.ps1') -Raw), '(?ms)^function Run\(.*?^\}').Value; Invoke-Expression ($text.Replace('function Run(', 'function Real-Run(').Replace('"$env:SystemRoot\System32\cmd.exe"', "'/bin/sh'").Replace("'/d /s /c `"'", "'-c `"'"))
    $script:Seen = @(); $see = { param($l) $script:Seen += $l; $false }; $f = "$Out/lines.txt"; $began = Get-Date
    $x = Real-Run '(echo one; echo two >&2; (sleep 40 &) ; echo three; exit 7)' $f $see; $s = ((Get-Date) - $began).TotalSeconds; Check ($x -eq 7) "its exit code: $x"; Check (($script:Seen -join ' ') -eq 'one two three') "its lines: $($script:Seen -join ' ')"; Check ($s -lt 12) "a helper that lives on is not waited for: $s seconds"
    $script:Seen = @(); $x = Real-Run 'i=0; while [ $i -lt 3000 ]; do i=$((i+1)); echo line $i; done; sleep 5; echo end' $f $see; Check ($x -eq 0 -and $script:Seen.Count -eq 3001 -and $script:Seen[-1] -eq 'end') "many lines, then a long silence: $($script:Seen.Count), $($script:Seen[-1])"; Check (@(Get-Content $f).Count -eq 3001) 'they stand in the file as well'
    $script:Seen = @(); $x = Real-Run 'exit 3' '' $see; Check ($x -eq 3 -and $script:Seen.Count -eq 0) 'a program that says nothing'
}
Write-Host '--- the game over the net with the real Git: small disk, bigger disk, news, an older engine, breaks in the middle'
if (Get-Command git -ErrorAction SilentlyContinue) {
    function Find-Git { return 'git' }
    function Run([string]$Line, [string]$File = '', [scriptblock]$Show = $null) { $o = @(& bash -c "$Line 2>&1"); $code = $LASTEXITCODE; if ($File) { [IO.File]::WriteAllText($File, ($o -join "`n")) }; if ($env:TALK) { $o | ForEach-Object { Write-Host "      $_" } }; return $code }
    function Git([string]$What) { $x = Run "git -c user.name=t -c user.email=t@t -C `"$Out/source`" $What"; if ($x -ne 0) { throw "git $What ended with $x" } }
    foreach ($n in 'game/unreal/Source/a.cpp', 'game/core/a.h', 'game/models/a.glm', 'game/story/a.txt', 'unreal/people.zip', 'page/film.mp4') { New-Thing "$Out/source/glacier-line/$n" 'one' }; Copy-Item (Join-Path $top 'GlacierLine.uproject') "$Out/source/glacier-line/game/unreal/GlacierLine.uproject"
    New-Item -ItemType Directory -Force -Path "$Out/source" | Out-Null; Git 'init -q -b work'; Git 'config uploadpack.allowFilter true'; Git 'config uploadpack.allowAnySHA1InWant true'; Git 'add -A'; Git 'commit -q -m one'
    $Repo = "file://$Out/source"; $Branch = 'work'; $script:Game = "$Out/real/game"; $script:Temp = "$Out/real/temp"; New-Item -ItemType Directory -Force -Path $script:Temp | Out-Null; $script:Project = "$($script:Game)/glacier-line/game/unreal/GlacierLine.uproject"; $script:AnyEngine = $true
    Remove-Item -Recurse -Force "$c/Program Files/Epic Games"; Remove-Item -Force "$c/ProgramData/Epic/UnrealEngineLauncher/LauncherInstalled.dat"; Give-Engine '5.7'
    function Here([string]$File) { return (Test-Path -LiteralPath "$($script:Game)/glacier-line/$File") }
    function Text([string]$File) { return (Get-Content -LiteralPath "$($script:Game)/glacier-line/$File" -Raw).Trim() }
    $script:Sick = @{free = 15 }; Check (Step-Game) 'the first time on a small disk'; Check ((Here 'game/core/a.h') -and -not (Here 'game/models/a.glm') -and -not (Here 'page/film.mp4')) 'only the source came'; Check ((Get-Content $script:Project -Raw) -match '"EngineAssociation": "5\.7"') 'the older engine stands in the project'; Check ($script:Done['game'] -eq 'source only') 'and it is noted'
    New-Thing "$Out/source/glacier-line/game/core/a.h" 'two'; Git 'commit -q -am two'; Check (Step-Game) 'the second time'; Check ((Text 'game/core/a.h') -eq 'two') 'a repair arrives although the project was changed for the older engine'
    New-Thing "$($script:Game)/.git/index.lock"; New-Thing "$Out/source/glacier-line/game/core/a.h" 'three'; Git 'commit -q -am three'; Check (Step-Game) 'after a Git that was cut off'; Check ((Text 'game/core/a.h') -eq 'three') 'its lock is taken away'
    $script:Sick = @{ }; Check (Step-Game) 'on a bigger disk'; Check ((Here 'game/models/a.glm') -and (Here 'unreal/people.zip') -and -not (Here 'page/film.mp4') -and $script:Done['game'] -eq 'ready') 'the rest follows'
    $script:Sick = @{free = 15 }; Check (Step-Game) 'the disk is nearly full again'; Check (Here 'game/models/a.glm') 'what is there stays'; $script:Sick = @{ }
    New-Thing "$($script:Game)/glacier-line/game/core/a.h" 'mine'; New-Thing "$Out/source/glacier-line/game/core/a.h" 'four'; Git 'commit -q -am four'; Check (Step-Game) 'a file was changed by hand'; Check ((Text 'game/core/a.h') -eq 'mine') 'it is left alone'
    Remove-Item -Recurse -Force $script:Game; [void](Run "git init -q `"$($script:Game)`""); Check (Step-Game) 'a fetch that broke before the first file'; Check ((Text 'game/core/a.h') -eq 'four' -and (Here 'game/models/a.glm')) 'it begins again'
    Remove-Item -Recurse -Force $script:Game; [void](Run "git clone -q --depth 1 --filter=blob:none --sparse -b work $Repo `"$($script:Game)`""); Check (-not (Here 'game/core/a.h')) 'a fetch that broke before the list of folders'; Check (Step-Game) 'goes on'; Check ((Text 'game/core/a.h') -eq 'four') 'and brings everything'
}
Remove-Item -Recurse -Force $Out; Write-Host "setup_pc: $($script:All - $script:Bad) of $($script:All) checks right"; exit [int]($script:Bad -gt 0)
