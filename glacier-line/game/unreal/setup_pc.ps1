# Glacier Line: makes a Windows PC ready for the game. It installs what is missing, fetches the game, builds it and opens it in Unreal.
# Right click on the Start button, choose Terminal (Admin) or PowerShell (Admin), say Yes, and paste this one line (an ordinary PowerShell does it as well, then Windows asks in between):
#
#   irm https://raw.githubusercontent.com/veeethefirstofhisname/BlackHoleeee/claude/practical-heisenberg-apc1qb/glacier-line/game/unreal/setup_pc.ps1 | iex
#
# It can be stopped and started again at any time: what is ready is left alone. The only thing nobody can do for you is the login in the window of Epic Games.
# From a file, with other wishes:   powershell -ExecutionPolicy Bypass -File setup_pc.ps1 -Where D:\GlacierLine -Steps build,make
# Works with the PowerShell that every Windows has (5.1). Everything it says also stands in setup.log, what is ready in setup.json, both in the folder of the game.
param(
    [string]$Where = '',                                                 # folder of the game. Empty: the open folder if it is called GlacierLine, otherwise C:\GlacierLine
    [string[]]$Steps = @('all'),                                         # look, git, engine, compiler, game, build, make, open. Only when they are named: play (the game in its own window, without the editor), pack (the finished program). none: only make the functions known (for the test)
    [string]$Branch = 'claude/practical-heisenberg-apc1qb',
    [string]$Want = '5.9',                                               # version of Unreal
    [switch]$AnyEngine,                                                  # also take an older Unreal that is already there
    [switch]$Final                                                       # for the step pack: the last version, faster and without a log
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'                                 # the blue bar makes downloads many times slower
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
$Repo = 'https://github.com/veeethefirstofhisname/BlackHoleeee'
$AllSteps = 'look', 'git', 'engine', 'compiler', 'game', 'build', 'make', 'open'
$MoreSteps = 'play', 'pack'                                               # never by themselves
$script:Done = [ordered]@{}
$script:AnyEngineAsked = [bool]$AnyEngine
$script:FinalAsked = [bool]$Final

# ------------------------------------------------------------------ small helpers
function Say([string]$Text, [string]$Colour = 'Gray') { Write-Host $Text -ForegroundColor $Colour; if ($script:Log) { Add-Content -LiteralPath $script:Log -Value ((Get-Date -Format 'HH:mm:ss ') + $Text) -Encoding UTF8 } }
function Title([string]$Text) { Say ''; Say "=== $Text" 'Cyan' }
function Note-State([string]$Step, [string]$Text) { $script:Done[$Step] = $Text; if ($script:State) { ($script:Done | ConvertTo-Json) | Set-Content -LiteralPath $script:State -Encoding UTF8 } }
function Is-Admin { try { return ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) } catch { return $false } }

# Runs a command line exactly as it stands and gives back its exit code. File: all lines go there. Show: a function that decides which lines the window shows.
# Some programs leave helpers behind that keep the pipe open (the compiler does): so it does not wait for the end of the pipe, but until the program has ended and nothing comes any more
function Run([string]$Line, [string]$File = '', [scriptblock]$Show = $null) {
    $i = New-Object System.Diagnostics.ProcessStartInfo; $i.FileName = "$env:SystemRoot\System32\cmd.exe"; $i.Arguments = '/d /s /c "' + $Line + ' 2>&1"'; $i.UseShellExecute = $false; $i.RedirectStandardOutput = $true; $i.CreateNoWindow = $true
    $p = [System.Diagnostics.Process]::Start($i); $w = $null; if ($File) { $w = New-Object System.IO.StreamWriter($File, $false) ; $w.AutoFlush = $true }
    try {
        $t = $p.StandardOutput.ReadLineAsync()
        while ($true) {
            $ended = $p.HasExited; if (-not $t.Wait(2000)) { if ($ended) { break }; continue }
            $l = $t.Result; if ($null -eq $l) { break }
            if ($w) { $w.WriteLine($l) }; if ($null -eq $Show -or (& $Show $l)) { Say "    $l" }; $t = $p.StandardOutput.ReadLineAsync()
        }
    } finally { if ($w) { $w.Dispose() } }
    $p.WaitForExit(); return $p.ExitCode
}

# Fetches a file and looks who has signed it: only programs of the maker we expect are started
function Fetch([string]$Url, [string]$To, [string]$Signer = '') {
    Say "    fetching $Url"
    for ($n = 1; ; $n++) { try { Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $To; break } catch { if ($n -ge 4) { throw "could not fetch ${Url}: $($_.Exception.Message)" }; Start-Sleep -Seconds (4 * $n) } }
    if ($Signer) {
        $s = Get-AuthenticodeSignature -LiteralPath $To
        if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch $Signer) { Remove-Item -LiteralPath $To -Force; throw "the file from $Url is not signed by $Signer ($($s.Status)). It was thrown away" }
    }
}
# How much room a step needs at least. A disk that runs full in the middle of an installer or of a build leaves half things behind, so it is said before
function Free-Space { return [math]::Round((Get-Item -LiteralPath $script:Where).PSDrive.Free / 1GB) }
function Need-Space([int]$Least, [string]$What) {
    $free = Free-Space; if ($free -ge $Least) { return }
    throw "only $free GB are free, and about $Least GB are needed for $What. Make the disk bigger (Vagon: switch the PC off, then Storage, Increase) or delete something, then start the same line again"
}
function First-Path([string[]]$List) { foreach ($p in $List) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } } return '' }

# ------------------------------------------------------------------ look: what kind of PC is this
function Add-Media([int]$Kind) {                                         # many rented PCs run Windows Server. It leaves out the media files that Unreal asks for when it starts
    $f = "$env:SystemRoot\System32\mfplat.dll"; if ($Kind -le 1 -or (Test-Path -LiteralPath $f)) { return }
    Say '    adding the media part that Windows Server leaves out. If Windows asks whether it may: Yes.'
    try { if (Is-Admin) { Install-WindowsFeature -Name Server-Media-Foundation | Out-Null } else { Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList '-NoProfile -Command Install-WindowsFeature -Name Server-Media-Foundation' -Wait } } catch { Say "    it said: $($_.Exception.Message)" }
    if (Test-Path -LiteralPath $f) { Say '    added' 'Green' } else { Say '    !! It is not there yet. If Unreal says later that mfplat.dll is missing, start Windows anew and then this line again.' 'Yellow' }
}
function Step-Look {
    Title 'This PC'
    $good = $true; $o = Get-CimInstance Win32_OperatingSystem; $memory = [math]::Round($o.TotalVisibleMemorySize / 1MB); $cpu = @(Get-CimInstance Win32_Processor); $threads = ($cpu | Measure-Object NumberOfLogicalProcessors -Sum).Sum
    Say "    $($o.Caption), $memory GB of memory, $($cpu[0].Name.Trim()) with $threads threads"
    $card = ''; $video = 0; $smi = First-Path @("$env:SystemRoot\System32\nvidia-smi.exe", "$env:ProgramFiles\NVIDIA Corporation\NVSMI\nvidia-smi.exe")
    if ($smi) { $q = @(& $smi '--query-gpu=name,memory.total,driver_version' '--format=csv,noheader,nounits' 2>$null); if ($q.Count -and $q[0] -match '^(.+?),\s*(\d+),\s*(\S+)') { $card = $Matches[1]; $video = [math]::Round([double]$Matches[2] / 1024); Say "    graphics card: $card, $video GB, driver $($Matches[3])" } }
    if (-not $card) { $v = @(Get-CimInstance Win32_VideoController | Where-Object { $_.Name -notmatch 'Basic|Remote|Virtual|Parsec' }); foreach ($x in $v) { $card = $x.Name; Say "    graphics card: $card, driver $($x.DriverVersion)" } }
    if (-not $card) { $good = $false; Say '    !! No real graphics card was found. The game needs one with ray tracing (NVIDIA RTX, A10G, T4, L4 or newer).' 'Yellow' }
    elseif ($video -and $video -lt 8) { Say "    !! The graphics card has only $video GB. It will run, but with lower settings." 'Yellow' }
    if ($memory -lt 30) { Say "    !! Only $memory GB of memory. 32 GB or more are better: making the project can stop in between and has to go on several times." 'Yellow' }
    $free = [math]::Round((Get-Item -LiteralPath $script:Where).PSDrive.Free / 1GB); Say "    $free GB are free on the disk of $script:Where"
    if (-not (Find-Engine -Any) -and $free -lt 150) { Say '    !! That is little. Unreal, the build tools and the game together need about 150 GB.' 'Yellow' }
    if (Is-Admin) { try { New-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -Value 1 -PropertyType DWord -Force | Out-Null } catch { } }
    Add-Media ([int]$o.ProductType)
    Note-State 'look' "$($o.Caption) | $memory GB | $threads threads | $card $video GB | $free GB free"; return $good
}

# ------------------------------------------------------------------ git: fetches the game
function Find-Git { $c = Get-Command git.exe -ErrorAction SilentlyContinue; if ($c) { return $c.Source }; return First-Path @("$env:ProgramFiles\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe") }
function Step-Git {
    Title 'Git (fetches the game)'
    if (-not (Find-Git)) {
        # GitHub answers 60 questions an hour for one address, and rented PCs share theirs: without an answer a version that is known to exist is taken
        $u = 'https://github.com/git-for-windows/git/releases/download/v2.51.0.windows.1/Git-2.51.0-64-bit.exe'; try { $r = Invoke-RestMethod -UseBasicParsing -Uri 'https://api.github.com/repos/git-for-windows/git/releases/latest'; $a = @($r.assets | Where-Object { $_.name -match '^Git-[\d.]+-64-bit\.exe$' })[0]; if ($a) { $u = $a.browser_download_url } } catch { Say '    the list of versions does not answer, a known version is taken' }
        $f = Join-Path $script:Temp 'git.exe'; Fetch $u $f 'Johannes Schindelin|Git for Windows|Open Source Developer'
        $w = '/VERYSILENT /NORESTART /SUPPRESSMSGBOXES /SP-'; if (-not (Is-Admin)) { $w += ' /CURRENTUSER' }
        $p = Start-Process -FilePath $f -ArgumentList $w -Wait -PassThru; if (-not (Find-Git)) { throw "the installer of Git ended with $($p.ExitCode)" }
    }
    Say "    there: $(Find-Git)" 'Green'; Note-State 'git' 'ready'; return $true
}

# ------------------------------------------------------------------ compiler: builds the parts of the game written in C++
function Find-Compiler {
    $w = First-Path @("${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"); if (-not $w) { return '' }
    # which compiler fits hangs on the engine that is here: 5.6 and 5.7 know no Visual Studio 2026 (18), 5.6 to 5.9 also take 14.38, only 5.9 asks for 17.14 or newer. 14.39 to 14.43 are refused by some of them, 14.51 by all
    $e = Find-Engine; $u = [version]$(if ($e) { Engine-Version $e } else { $Want }); $range = $(if ($u -lt [version]'5.8') { '[17.8,18.0)' } elseif ($u -lt [version]'5.9') { '[17.8,)' } else { '[17.14,)' }); $good = $(if ($u -lt [version]'5.6') { '^14\.38\.' } else { '^14\.(38|4[4-9]|50)\.' })
    foreach ($p in @(& $w -all -products * -version $range -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2>$null)) {
        $v = @(Get-ChildItem -LiteralPath (Join-Path $p 'VC\Tools\MSVC') -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match $good -and (Test-Path -LiteralPath (Join-Path $_.FullName 'bin\Hostx64\x64\cl.exe')) -and (Test-Path -LiteralPath (Join-Path $_.FullName 'bin\Hostx64\x64\link.exe')) -and (Test-Path -LiteralPath (Join-Path $_.FullName 'lib\x64\msvcrt.lib')) } | Sort-Object Name)          # an installation that was cut in the middle does not count
        if ($v.Count) { return "$p, MSVC $($v[-1].Name)" }
    }
    return ''
}
function Find-Sdk { $d = "${env:ProgramFiles(x86)}\Windows Kits\10\Include"; $v = @(Get-ChildItem -LiteralPath $d -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^10\.0\.(\d+)\.' -and [int]$Matches[1] -ge 22621 -and (Test-Path -LiteralPath (Join-Path $_.FullName 'um\windows.h')) } | Sort-Object Name); if ($v.Count) { return $v[-1].Name }; return '' }
function Step-Compiler {
    Title 'Build tools of Microsoft (Visual Studio 2022, only the parts that are needed)'
    while (Get-Process -Name 'vs_BuildTools', 'vs_setup_bootstrapper' -ErrorAction SilentlyContinue) { Say '    an installer of Visual Studio is still at work, waiting for it'; Start-Sleep -Seconds 15 }          # this window was closed in the middle and opened again
    if (-not (Find-Compiler) -or -not (Find-Sdk)) {
        Need-Space 8 'the build tools'
        Say '    This takes 5 to 20 minutes. If Windows asks whether the installer may change something: Yes.'
        $f = Join-Path $script:Temp 'vs_BuildTools.exe'; Fetch 'https://aka.ms/vs/17/release/vs_BuildTools.exe' $f 'Microsoft Corporation'
        $parts = 'Microsoft.VisualStudio.Workload.VCTools', 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', 'Microsoft.VisualStudio.Component.Windows11SDK.26100', 'Microsoft.Net.Component.4.8.1.SDK', 'Microsoft.Net.Component.4.8.1.TargetingPack', 'Microsoft.Net.Component.4.6.2.TargetingPack'
        if ((Engine-Version (Find-Engine -Any)) -match '^5\.[0-5]$') { $parts += 'Microsoft.VisualStudio.Component.VC.14.38.17.8.x86.x64' }          # an old engine that was forced with -AnyEngine does not take the newest compiler
        $h = @{}; if (-not (Is-Admin)) { $h.Verb = 'RunAs' }          # a quiet installer ends at once with 5007 when it has to ask for the rights itself
        $p = Start-Process @h -FilePath $f -ArgumentList ('--quiet --wait --norestart --nocache ' + (($parts | ForEach-Object { "--add $_" }) -join ' ')) -Wait -PassThru
        if ($p.ExitCode -notin 0, 3010) { Say "    the installer ended with $($p.ExitCode)" 'Yellow' }
        if (-not (Find-Compiler) -or -not (Find-Sdk)) { throw "the build tools are not there (installer: $($p.ExitCode)). Its report lies in $env:TEMP, files dd_*.log" }
        if ($p.ExitCode -eq 3010) { Say '    Windows wants to start anew some time. That can wait.' }
    }
    Say "    there: $(Find-Compiler), Windows SDK $(Find-Sdk)" 'Green'; Note-State 'compiler' "$(Find-Compiler) | SDK $(Find-Sdk)"; return $true
}

# ------------------------------------------------------------------ engine: Unreal itself. Epic gives it only to people who log in, so this part needs you for a minute
function Engine-Version([string]$Folder) { try { $v = Get-Content -LiteralPath (Join-Path $Folder 'Engine\Build\Build.version') -Raw | ConvertFrom-Json; return "$($v.MajorVersion).$($v.MinorVersion)" } catch { return '' } }
function Find-Engine([switch]$Any) {
    $list = @(); $finished = @(); $half = @(); $dat = "$env:ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat"
    foreach ($f in @(Get-ChildItem -Path "$env:ProgramData\Epic\EpicGamesLauncher\Data\Manifests\*.item" -ErrorAction SilentlyContinue)) { try { $m = Get-Content -LiteralPath $f.FullName -Raw | ConvertFrom-Json; if ($m.bIsIncompleteInstall) { $half += "$($m.InstallLocation)".Replace('/', '\').TrimEnd('\') } } catch { } }
    if (Test-Path -LiteralPath $dat) { try { foreach ($x in (Get-Content -LiteralPath $dat -Raw | ConvertFrom-Json).InstallationList) { if ($x.AppName -match '^UE_\d') { $list += $x.InstallLocation; $finished += $x.InstallLocation.TrimEnd('\') } } } catch { } }
    foreach ($k in @(Get-ChildItem 'HKLM:\SOFTWARE\EpicGames\Unreal Engine' -ErrorAction SilentlyContinue)) { $list += (Get-ItemProperty -Path $k.PSPath -ErrorAction SilentlyContinue).InstalledDirectory }
    foreach ($d in @(Get-PSDrive -PSProvider FileSystem)) { foreach ($m in 'Program Files\Epic Games\UE_*', 'Epic Games\UE_*', 'UE_*', 'UnrealEngine*') { $list += @(Get-ChildItem -Path (Join-Path $d.Root $m) -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) } }
    $best = ''; $number = [version]'0.0'
    foreach ($x in ($list | Where-Object { $_ } | ForEach-Object { $_.TrimEnd('\') } | Select-Object -Unique)) {
        if (-not (Test-Path -LiteralPath (Join-Path $x 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe')) -or -not (Test-Path -LiteralPath (Join-Path $x 'Engine\Build\BatchFiles\Build.bat'))) { continue }
        if ($x -in $half -or ($x -notin $finished -and (Test-Path -LiteralPath (Join-Path $x '.egstore\bps')))) { continue }       # the launcher is still working on it
        $v = Engine-Version $x; if (-not $v) { continue }; if ($v -eq $Want) { return $x }; if (($Any -or $AnyEngine) -and [version]$v -gt $number) { $best = $x; $number = [version]$v }
    }
    return $best
}
function Find-Launcher { return First-Path @("${env:ProgramFiles(x86)}\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe", "$env:ProgramFiles\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe", "${env:ProgramFiles(x86)}\Epic Games\Launcher\Portal\Binaries\Win32\EpicGamesLauncher.exe") }
function Step-Engine {
    Title "Unreal Engine $Want"
    if (-not (Find-Engine)) {
        $other = Find-Engine -Any; if ($other) { Say "    Unreal $(Engine-Version $other) is here ($other), but the game is made for $Want." 'Yellow' }
        Need-Space 70 "Unreal $Want$(if ($other) { ' beside it' })"
        if (-not (Find-Launcher)) {
            $f = Join-Path $script:Temp 'EpicInstaller.msi'; Fetch 'https://launcher-public-service-prod06.ol.epicgames.com/launcher/api/installer/download/EpicGamesLauncherInstaller.msi' $f 'Epic Games'
            $p = Start-Process -FilePath 'msiexec.exe' -ArgumentList "/i `"$f`" /qb /norestart" -Wait -PassThru; if (-not (Find-Launcher)) { throw "the installer of the Epic Games Launcher ended with $($p.ExitCode)" }
        }
        Start-Process -FilePath (Find-Launcher)
        Say ''; Say '    NOW YOU, in the window of Epic Games:' 'Yellow'
        Say '      1. Log in. A free account is enough.' 'Yellow'; Say '      2. On the left choose Unreal Engine, at the top Library.' 'Yellow'
        Say "      3. Click the + beside ENGINE VERSIONS, choose $Want in the new box, then Install." 'Yellow'; Say '      4. Before the last click: Options. Take away only: Android, iOS, tvOS, Linux, starter content, engine source, symbols. Leave everything else as it is.' 'Yellow'
        Say '    This window waits and goes on by itself as soon as Unreal is there.' 'Yellow'; Say ''
        $t = 0; while (-not (Find-Engine)) { Start-Sleep -Seconds 15; $t += 15; if ($t % 300 -eq 0) { Say "    still waiting for Unreal $Want ($($t / 60) minutes), $([math]::Round((Get-Item -LiteralPath $script:Where).PSDrive.Free / 1GB)) GB free" } }
        Start-Sleep -Seconds 5
    }
    $e = Find-Engine; Say "    there: $e, version $(Engine-Version $e)" 'Green'; Note-State 'engine' "$e | $(Engine-Version $e)"; return $true
}

# ------------------------------------------------------------------ game: the files of the game, not the film and the page
function Step-Game {
    Title 'The game itself'
    $g = Find-Git; if (-not $g) { throw 'Git is missing: run the step git first' }; $to = $script:Game; $q = "`"$g`" -c safe.directory=* -C `"$to`""; $new = $false; $there = Test-Path -LiteralPath (Join-Path $to '.git')
    if ($there -and -not (Test-Path -LiteralPath (Join-Path $to 'glacier-line')) -and (Run "$q rev-parse -q --verify HEAD" '' { $false }) -ne 0) { Remove-Item -LiteralPath $to -Recurse -Force; $there = $false }          # a fetch that was cut off before the first file came: nothing of anybody can be in there
    if (-not $there) {
        $new = $true
        if ((Run "`"$g`" clone --depth 1 --filter=blob:none --sparse -c core.autocrlf=false -c core.longpaths=true -b $Branch $Repo `"$to`"" (Join-Path $script:Temp 'clone.log')) -ne 0) { throw 'the game could not be fetched' }
    } else {
        if (-not (Get-Process -Name git -ErrorAction SilentlyContinue)) { Get-ChildItem -LiteralPath (Join-Path $to '.git') -Recurse -Force -Filter '*.lock' | Remove-Item -Force }          # what a Git that was cut off leaves behind
        if (Test-Path -LiteralPath $script:Project) { $s = Get-Content -LiteralPath $script:Project -Raw; $n = $s -replace '("EngineAssociation":\s*")[^"]*(")', '${1}5.9${2}'; if ($n -ne $s) { Set-Content -LiteralPath $script:Project -Value $n -Encoding ASCII -NoNewline } }          # our own change for an older engine (below) must not look like a change by hand
    }
    # below 30 GB nothing can be made anyway (Step-Make): then only the source comes, 8 MB in place of 2.5 GB. The rest follows by itself when the disk is bigger
    $some = (Free-Space) -lt 30 -and -not (Test-Path -LiteralPath (Join-Path $to 'glacier-line\game\models')); $what = $(if ($some) { '/glacier-line/game/unreal/ /glacier-line/game/core/' } else { '/glacier-line/game/ /glacier-line/unreal/people.zip' })
    if ((Run "$q sparse-checkout set --no-cone $what" (Join-Path $script:Temp 'files.log')) -ne 0) { throw 'the files of the game could not be fetched' }
    if (-not $new) {
        $own = Join-Path $script:Temp 'status.log'; $c = Run "$q status --porcelain --untracked-files=no" $own { $false }
        if ($c -eq 0 -and (Test-Path -LiteralPath $own) -and (Get-Item -LiteralPath $own).Length -gt 0) { Say '    Files of the game were changed on this PC (temp\status.log). They stay as they are, nothing new is fetched.' 'Yellow' }
        elseif ((Run "$q pull --ff-only --depth 100000 origin $Branch" (Join-Path $script:Temp 'pull.log')) -ne 0) { Say '    Nothing new could be fetched. It goes on with the files that are here.' 'Yellow' }
    }
    if (-not (Test-Path -LiteralPath $script:Project)) { throw "$script:Project is missing" }
    $e = Find-Engine; if ($e) { $v = Engine-Version $e; $s = Get-Content -LiteralPath $script:Project -Raw; $n = $s -replace '("EngineAssociation":\s*")[^"]*(")', "`${1}$v`${2}"; if ($n -ne $s) { Set-Content -LiteralPath $script:Project -Value $n -Encoding ASCII -NoNewline } }          # an older engine that was allowed (-AnyEngine) must not ask whether it may open the project
    Say "    there: $to$(if ($some) { ' (only the source, the disk is too small for the rest)' })" 'Green'; Note-State 'game' $(if ($some) { 'source only' } else { 'ready' }); return $true
}

# ------------------------------------------------------------------ build: the C++ part
function Step-Build {
    Title 'Building the C++ part'
    $e = Find-Engine; if (-not $e) { throw "Unreal $Want is missing: run the step engine first" }; $f = Join-Path $script:Where 'build.log'
    if (-not (Test-Path -LiteralPath (Join-Path (Split-Path $script:Project) 'Intermediate\Build'))) { Need-Space 4 'building' }
    # the numbers for friends (README.md) came, changed or went: the build rules only look at them again when they are newer themselves
    $a = Join-Path (Split-Path $script:Project) 'Content\Data\friends.json'; $b = Join-Path (Split-Path $script:Project) 'Source\GlacierLine\GlacierLine.Build.cs'; $now = 'none'; if (Test-Path -LiteralPath $a) { $now = 'from ' + (Get-Item -LiteralPath $a).LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') }
    if ("$($script:Done['friends'])" -ne $now) { if (($script:Done['friends'] -or $now -ne 'none') -and (Test-Path -LiteralPath $b)) { (Get-Item -LiteralPath $b).LastWriteTime = Get-Date; Say '    the numbers for friends have changed, the game is built with them' }; Note-State 'friends' $now }
    $n = Run "`"$e\Engine\Build\BatchFiles\Build.bat`" GlacierLineEditor Win64 Development -Project=`"$script:Project`" -WaitMutex -NoUBA -MaxParallelActions=$([Environment]::ProcessorCount)" $f { param($l) $l -match '^\[\d+/\d+\]|error|Result|Total execution|warning C4|Using .*(compiler|SDK|toolchain)' }          # the build tool counts only whole cores (2 on a small rented PC), and its accelerator keeps a store of its own on the disk
    if ($n -ne 0) { Note-State 'build' "failed ($n), see build.log"; Say '    The C++ part could not be built. The lines with "error" above say why, the whole text stands in build.log.' 'Red'; Say '    This is work for Claude.' 'Red'; return $false }
    Say '    built' 'Green'; Note-State 'build' 'ready'; return $true
}

# ------------------------------------------------------------------ make: pictures, materials, meshes, sounds, map. Unreal stops itself before the memory is full, then it goes on with a new start
function Step-Make {
    Title 'Making pictures, materials, models, sounds and the map (the long part)'
    $e = Find-Engine; if (-not $e) { throw "Unreal $Want is missing: run the step engine first" }; $f = Join-Path $script:Where 'make.log'; $before = $null
    if ($script:Done['game'] -eq 'source only') { Need-Space 60 'making everything'; throw 'only the source of the game is here, because the disk was small. It is bigger now: start the same line again, then the rest is fetched' }
    if (-not (Test-Path -LiteralPath (Join-Path (Split-Path $script:Project) 'Saved\gl_stamps.json'))) { Need-Space 60 'making everything' }
    for ($n = 1; $n -le 12; $n++) {
        $script:Last = ''; Say "    start $n"
        $x = Run "`"$e\Engine\Binaries\Win64\UnrealEditor-Cmd.exe`" `"$script:Project`" -run=pythonscript -script=`"gl_setup.py all`" -AllowCommandletRendering -unattended -stdout -FullStdOutLogOutput" $f { param($l) if ($l -cmatch 'GLACIER LINE (READY|NOT READY)') { $script:Last = $l }; $l -cmatch 'Glacier Line:|GLACIER LINE|LogGl(Import|acierLine)|LogPython: Error|Fatal error|Unhandled Exception' }
        if ($script:Last -cmatch 'GLACIER LINE READY') { Say '    everything is there' 'Green'; Note-State 'make' 'ready'; return $true }
        $stamps = Join-Path (Split-Path $script:Project) 'Saved\gl_stamps.json'; $now = ''; if (Test-Path -LiteralPath $stamps) { $now = [IO.File]::ReadAllText($stamps) }
        Note-State 'make' "start $n ended with $x, $($now.Length) letters of stamps: $script:Last"
        if ($now -ceq $before) { break }; $before = $now                 # a start that changed nothing: once more does not help. (The text, not its length: what stopped the program is counted in there, and after two times it is left out)
    }
    Say '    Not everything is there yet. The last lines above and the file Saved\gl_report.json in the project say what is missing.' 'Yellow'; return $false
}

function Step-Open {
    Title 'Opening the game'
    $e = Find-Engine; if (-not $e) { throw "Unreal $Want is missing" }
    Start-Process -FilePath "$e\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$script:Project`""
    Say '    Unreal opens now. The first time it prepares the small programs of the graphics card for a while: a number counts down at the bottom right.' 'Green'
    Say '    Then: the green Play button at the top, or Alt + P. Esc ends the game.' 'Green'; Note-State 'open' 'started'; return $true
}

# ------------------------------------------------------------------ play: the game in its own window, as a player sees it. Quicker than the editor and with more memory for the picture
function Step-Play {
    Title 'Starting the game without the editor'
    $e = Find-Engine; if (-not $e) { throw "Unreal $Want is missing" }
    Start-Process -FilePath "$e\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList "`"$script:Project`" -game -fullscreen"
    Say '    The game opens by itself. The first start takes some minutes, then its menu appears. Alt + F4 closes it.' 'Green'; Note-State 'play' 'started'; return $true
}

# ------------------------------------------------------------------ pack: the finished program, a folder that also runs on a PC without Unreal
function Step-Pack {
    $kind = $(if ($script:FinalAsked) { 'Shipping' } else { 'Development' }); Title "Making the finished program ($kind, takes long the first time)"
    $e = Find-Engine; if (-not $e) { throw "Unreal $Want is missing: run the step engine first" }; $f = Join-Path $script:Where 'pack.log'; $to = Join-Path $script:Where 'finished'
    if (-not (Test-Path -LiteralPath (Join-Path (Split-Path $script:Project) 'Saved\gl_stamps.json'))) { throw 'run the step make first' }
    if (-not (Test-Path -LiteralPath (Join-Path (Split-Path $script:Project) 'Saved\Cooked'))) { Need-Space 40 'the finished program' }
    $n = Run "`"$e\Engine\Build\BatchFiles\RunUAT.bat`" BuildCookRun -project=`"$script:Project`" -noP4 -utf8output -platform=Win64 -clientconfig=$kind -build -cook -stage -pak -archive -archivedirectory=`"$to`"" $f { param($l) $l -match 'BUILD (SUCCESSFUL|FAILED)|\*{8,}.*COMMAND|Cooked packages \d+000 |Error: |error C\d+|ExitCode=' }
    $x = @(Get-ChildItem -LiteralPath $to -Filter 'GlacierLine.exe' -Recurse -Depth 2 -ErrorAction SilentlyContinue)[0]
    if ($n -ne 0 -or -not $x) { Note-State 'pack' "failed ($n), see pack.log"; Say '    The program could not be made. The whole text stands in pack.log.' 'Red'; return $false }
    Say "    ready: $($x.FullName)" 'Green'; Say '    Copy the whole folder Windows to give it to somebody. It needs no Unreal, only Windows and a graphics card with ray tracing.' 'Green'; Note-State 'pack' "ready ($kind)"; return $true
}

# ------------------------------------------------------------------ when it stops: everything that Claude needs to know, as one text that can be pasted into the chat
function Important([string]$File, [string]$Find, [int]$Most) {
    if (-not (Test-Path -LiteralPath $File)) { return }
    $a = @([IO.File]::ReadAllLines($File)); $h = @($a | Where-Object { $_ -match $Find } | ForEach-Object { if ($_.Length -gt 420) { $_.Substring(0, 420) } else { $_ } } | Select-Object -Unique | Select-Object -First $Most)
    "--- $(Split-Path $File -Leaf), $($a.Count) lines. The important ones:"; $h; '--- its end:'; $a | Select-Object -Last 8 | ForEach-Object { if ($_.Length -gt 300) { $_.Substring(0, 300) } else { $_ } }
}
function Give-Report([string]$Step) {
    $l = @("Glacier Line on the PC stopped at the step '$Step'."); foreach ($k in $script:Done.Keys) { $l += "${k}: $($script:Done[$k])" }
    if ($Step -eq 'build') { $l += Important (Join-Path $script:Where 'build.log') '(fatal )?error [A-Z]+\d+|: error|ERROR:|unresolved external|warning C\d+|Result:|Using .*compiler' 90 }
    if ($Step -eq 'make') {
        $l += Important (Join-Path $script:Where 'make.log') 'GLACIER LINE|LogPython: Error|LogGl(Import|acierLine): Error|Fatal error|Unhandled Exception|Assertion failed|Failed to compile' 60
        $r = Join-Path (Split-Path $script:Project) 'Saved\gl_report.json'; if (Test-Path -LiteralPath $r) { $t = [IO.File]::ReadAllText($r); if ($t.Length -gt 4000) { $t = $t.Substring(0, 4000) }; $l += '--- gl_report.json:', $t }
    }
    if ($Step -eq 'pack') { $l += Important (Join-Path $script:Where 'pack.log') 'Error: |error [A-Z]+\d+|ERROR:|Unhandled|Fatal error|Assertion failed|ExitCode=|BUILD FAILED|Unknown Cook Failure' 80 }
    if (Test-Path -LiteralPath $script:Log) { $l += '--- setup.log, its end:'; $l += @(Get-Content -LiteralPath $script:Log -Tail 14) }
    $t = $l -join "`r`n"                                                  # without the names of the folder, of the person and of the PC
    foreach ($q in @(@("$script:Game\glacier-line\game\unreal\", ''), @($env:USERPROFILE, '~'), @($env:USERNAME, 'user'), @($env:COMPUTERNAME, 'pc'))) { if ($q[0] -and $q[0].Length -gt 2) { $t = $t -replace [regex]::Escape($q[0]), $q[1] } }
    if ($t.Length -gt 16000) { $t = $t.Substring(0, 16000) + "`r`n(the rest is cut off)" }
    $f = Join-Path $script:Where 'report.txt'; Set-Content -LiteralPath $f -Value $t -Encoding UTF8; $there = $true; try { Set-Clipboard -Value $t } catch { $there = $false }
    Say ''
    if ($there) { Say 'What went wrong is copied already. Open the chat with Claude on this PC (claude.ai), click into the text field, press Ctrl + V and send it.' 'White'; Say "It also stands in $f." }
    else { Say "Open $f, copy everything in it and send it to Claude in the chat." 'White' }
}

# ------------------------------------------------------------------ all in their order
function Start-All {
    if (-not $Where) { $here = (Get-Location).ProviderPath; if ((Split-Path $here -Leaf) -eq 'GlacierLine') { $script:Where = $here } else { $script:Where = 'C:\GlacierLine' } } else { $script:Where = $Where }
    New-Item -ItemType Directory -Force -Path $script:Where | Out-Null; $script:Temp = Join-Path $script:Where 'temp'; New-Item -ItemType Directory -Force -Path $script:Temp | Out-Null
    $script:Log = Join-Path $script:Where 'setup.log'; $script:State = Join-Path $script:Where 'setup.json'; $script:Game = Join-Path $script:Where 'game'; $script:Project = Join-Path $script:Game 'glacier-line\game\unreal\GlacierLine.uproject'
    if (Test-Path -LiteralPath $script:State) { try { $o = Get-Content -LiteralPath $script:State -Raw | ConvertFrom-Json; foreach ($q in $o.PSObject.Properties) { $script:Done[$q.Name] = $q.Value } } catch { } }
    $words = @($Steps | ForEach-Object { $_ -split '[,\s]+' } | Where-Object { $_ }); $strange = @($words | Where-Object { $_ -ne 'all' -and $_ -notin ($AllSteps + $MoreSteps) }); if ($strange.Count) { Say "There is no step $($strange -join ', '). The steps are: $(($AllSteps + $MoreSteps) -join ' ')" 'Red'; return $false }
    $todo = @($AllSteps | Where-Object { $_ -in $words -or 'all' -in $words }) + @($MoreSteps | Where-Object { $_ -in $words }); Say "Glacier Line, folder $script:Where, steps: $($todo -join ' ')" 'White'
    $script:AnyEngine = [bool]$script:AnyEngineAsked
    if (-not $script:AnyEngine -and -not (Find-Engine) -and (Free-Space) -lt 70) {                                  # a rented PC often brings an Unreal along and has no room for a second one. An older one is good enough to find mistakes with
        $o = Find-Engine -Any; if ($o -and [version](Engine-Version $o) -ge [version]'5.6') { $script:AnyEngine = $true; Say "There is no room for Unreal $Want, but Unreal $(Engine-Version $o) is here already, so that one is used for now." 'Yellow' }
    }
    if ('all' -in $words) { Say 'On a rented PC: choose Always On (Run in Background) while this works, otherwise it may switch itself off. And switch the PC off yourself when you are finished.' 'White' }
    $missed = $false
    foreach ($s in $todo) {
        $ok = $false; try { $ok = [bool]@(& ('Step-' + $s.Substring(0, 1).ToUpper() + $s.Substring(1)))[-1] } catch { Say "    stopped: $($_.Exception.Message)" 'Red'; Note-State $s "stopped: $($_.Exception.Message)" }
        if (-not $ok -and $s -eq 'make' -and 'open' -in $todo -and $script:Last -cmatch 'GLACIER LINE NOT READY: \d' -and $script:Last -cnotmatch '\d (map|parts in C\+\+)' -and (Test-Path -LiteralPath (Join-Path (Split-Path $script:Project) 'Content\Maps\Valley.umap'))) { try { Give-Report $s } catch { }; Say '    The valley is there, so it is opened all the same. What is missing looks grey or is not there. The same line again tries only what is missing.' 'Yellow'; $missed = $true; continue }
        if (-not $ok -and $s -ne 'look') { Say ''; Say "It stopped at the step '$s'. Start the same line again to go on from here." 'Yellow'; try { Give-Report $s } catch { Say "    (no report: $($_.Exception.Message))" }; return $false }
    }
    Say ''; Say 'Finished.' 'Green'; return (-not $missed)
}
if ('none' -notin $Steps) { [void](Start-All) }
